import json
import urllib.error
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import Business, BusinessMembership
from inventory.models import Product, StockMovement
from orders.services import create_sale


class _FakeHTTPResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode('utf-8')

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


@override_settings(GEMINI_API_KEY='test-secret-key-do-not-leak', GEMINI_MODEL='gemini-2.5-flash')
class AssistantAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username='ai-admin')
        self.staff = user_model.objects.create_user(username='ai-staff')
        self.outsider = user_model.objects.create_user(username='ai-outsider')
        self.other_admin = user_model.objects.create_user(username='ai-other-admin')

        self.business = Business.objects.create(name='Alpha Roastery')
        self.other_business = Business.objects.create(name='Secret Rival Store')

        BusinessMembership.objects.create(
            user=self.admin,
            business=self.business,
            role=BusinessMembership.Role.ADMIN,
        )
        BusinessMembership.objects.create(
            user=self.staff,
            business=self.business,
            role=BusinessMembership.Role.STAFF,
        )
        BusinessMembership.objects.create(
            user=self.other_admin,
            business=self.other_business,
            role=BusinessMembership.Role.ADMIN,
        )

        self.product = Product.objects.create(
            business=self.business,
            name='House Espresso',
            sku='ALPHA-ESP',
            cost_price=Decimal('6.00'),
            selling_price=Decimal('12.00'),
            quantity_on_hand=Decimal('10.000'),
            reorder_level=Decimal('5.000'),
        )
        self.other_product = Product.objects.create(
            business=self.other_business,
            name='Rival Secret Blend',
            sku='RIVAL-999',
            cost_price=Decimal('10.00'),
            selling_price=Decimal('25.00'),
            quantity_on_hand=Decimal('10.000'),
            reorder_level=Decimal('5.000'),
        )

        create_sale(
            business=self.business,
            customer=None,
            items=[{
                'product': self.product,
                'quantity': Decimal('6.000'),
                'unit_price': Decimal('12.00'),
            }],
        )
        create_sale(
            business=self.other_business,
            customer=None,
            items=[{
                'product': self.other_product,
                'quantity': Decimal('9.000'),
                'unit_price': Decimal('25.00'),
            }],
        )
        self.product.refresh_from_db()

        self.chat_url = reverse(
            'business-ai-assistant-chat',
            kwargs={'business_id': self.business.pk},
        )
        self.client.force_authenticate(user=self.admin)

    def tearDown(self):
        cache.clear()

    def _mock_gemini_success(self, text='Summary based on authorized data.'):
        return _FakeHTTPResponse({
            'candidates': [{
                'content': {
                    'parts': [{'text': text}],
                },
            }],
        })

    def test_admin_sales_summary_uses_authorized_business_context_only_and_is_read_only(self):
        captured = {}
        stock_before = self.product.quantity_on_hand
        movements_before = StockMovement.objects.count()

        def fake_urlopen(request, timeout=20):
            captured['url'] = request.full_url
            captured['headers'] = dict(request.header_items())
            captured['body'] = json.loads(request.data.decode('utf-8'))
            return self._mock_gemini_success('Sales revenue is 72.00 from 6 units.')

        with patch('ai_assistant.services.urllib.request.urlopen', side_effect=fake_urlopen):
            response = self.client.post(
                self.chat_url,
                {
                    'mode': 'sales_summary',
                    'question': 'Summarize recent sales and low-stock risks.',
                },
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['advisory_only'])
        self.assertEqual(response.data['mode'], 'sales_summary')
        self.assertEqual(
            response.data['answer'],
            'Sales revenue is 72.00 from 6 units.',
        )
        self.assertEqual(
            response.data['context_summary']['total_sales_revenue'],
            '72.00',
        )
        self.assertNotIn('test-secret-key-do-not-leak', captured['url'])
        self.assertEqual(
            captured['headers'].get('X-goog-api-key'),
            'test-secret-key-do-not-leak',
        )

        prompt_text = captured['body']['contents'][0]['parts'][0]['text']
        self.assertIn('Alpha Roastery', prompt_text)
        self.assertIn('House Espresso', prompt_text)
        self.assertIn('72.00', prompt_text)
        self.assertNotIn('Secret Rival Store', prompt_text)
        self.assertNotIn('Rival Secret Blend', prompt_text)
        self.assertNotIn('RIVAL-999', prompt_text)

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, stock_before)
        self.assertEqual(StockMovement.objects.count(), movements_before)

    def test_staff_can_explain_low_stock_and_forecast_but_cannot_access_sales_financials(self):
        self.client.force_authenticate(user=self.staff)
        captured = {}

        def fake_urlopen(request, timeout=20):
            captured['body'] = json.loads(request.data.decode('utf-8'))
            return self._mock_gemini_success('House Espresso is below reorder level.')

        with patch('ai_assistant.services.urllib.request.urlopen', side_effect=fake_urlopen):
            low_stock_response = self.client.post(
                self.chat_url,
                {
                    'mode': 'forecast_explain',
                    'question': 'Which items need restocking soon?',
                },
                format='json',
            )

        self.assertEqual(low_stock_response.status_code, status.HTTP_200_OK)
        self.assertNotIn(
            'total_sales_revenue',
            low_stock_response.data['context_summary'],
        )
        prompt_text = captured['body']['contents'][0]['parts'][0]['text']
        self.assertIn('House Espresso', prompt_text)
        self.assertNotIn('total_sales_revenue', prompt_text)
        self.assertNotIn('total_stock_value_cost', prompt_text)

        with patch('ai_assistant.services.urllib.request.urlopen') as mock_open:
            denied_response = self.client.post(
                self.chat_url,
                {
                    'mode': 'sales_summary',
                    'question': 'What is our total revenue?',
                },
                format='json',
            )

        self.assertEqual(denied_response.status_code, status.HTTP_403_FORBIDDEN)
        mock_open.assert_not_called()

    def test_unauthorized_users_cannot_access_business_assistant(self):
        for user in (self.outsider, self.other_admin, None):
            self.client.force_authenticate(user=user)
            with patch('ai_assistant.services.urllib.request.urlopen') as mock_open:
                response = self.client.post(
                    self.chat_url,
                    {'question': 'Show inventory data.'},
                    format='json',
                )
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
            mock_open.assert_not_called()

    def test_rejects_invalid_questions_and_unexpected_fields(self):
        blank_question = self.client.post(
            self.chat_url,
            {'question': '   '},
            format='json',
        )
        forged_context = self.client.post(
            self.chat_url,
            {
                'question': 'Summarize sales',
                'context': {'total_sales_revenue': '999999.00'},
                'role': 'admin',
            },
            format='json',
        )

        self.assertEqual(blank_question.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('question', blank_question.data)
        self.assertEqual(forged_context.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('context', forged_context.data)
        self.assertIn('role', forged_context.data)

    @override_settings(GEMINI_API_KEY='')
    def test_missing_api_key_returns_503_without_calling_provider(self):
        with patch('ai_assistant.services.urllib.request.urlopen') as mock_open:
            response = self.client.post(
                self.chat_url,
                {'question': 'Explain low stock items.'},
                format='json',
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
        mock_open.assert_not_called()

    def test_provider_failure_returns_502_without_exposing_secrets(self):
        with patch(
            'ai_assistant.services.urllib.request.urlopen',
            side_effect=urllib.error.URLError('timeout'),
        ):
            response = self.client.post(
                self.chat_url,
                {'question': 'Explain low stock items.'},
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertNotIn('test-secret-key-do-not-leak', str(response.data))

    def test_rate_limit_enforces_usage_cap(self):
        cache.clear()
        with (
            patch.dict(ScopedRateThrottle.THROTTLE_RATES, {'ai_assistant': '2/minute'}),
            patch(
                'ai_assistant.services.urllib.request.urlopen',
                return_value=self._mock_gemini_success('OK'),
            ),
        ):
            first = self.client.post(
                self.chat_url,
                {'question': 'Check 1'},
                format='json',
            )
            second = self.client.post(
                self.chat_url,
                {'question': 'Check 2'},
                format='json',
            )
            third = self.client.post(
                self.chat_url,
                {'question': 'Check 3'},
                format='json',
            )

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(third.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
