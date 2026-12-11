import csv
import io
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from accounts.models import Business, BusinessMembership
from customers.models import Customer
from inventory.models import Category, Product, StockMovement
from orders.models import Sale
from orders.services import create_sale

from .forecasting import calculate_product_forecast


class AnalyticsAPITests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username='analytics-admin')
        self.staff = user_model.objects.create_user(username='analytics-staff')
        self.outsider = user_model.objects.create_user(username='analytics-outsider')
        self.business = Business.objects.create(name='Analytics Store')
        self.other_business = Business.objects.create(name='Other Analytics Store')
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

        self.beverages = Category.objects.create(
            business=self.business,
            name='Beverages',
        )
        self.coffee = Product.objects.create(
            business=self.business,
            category=self.beverages,
            name='Coffee Beans',
            sku='COFFEE-1',
            cost_price=Decimal('5.00'),
            selling_price=Decimal('10.00'),
            quantity_on_hand=Decimal('10.000'),
            reorder_level=Decimal('3.000'),
        )
        self.tea = Product.objects.create(
            business=self.business,
            name='=SUM(1,1) Green Tea',
            sku='TEA-1',
            cost_price=Decimal('4.00'),
            selling_price=Decimal('9.00'),
            quantity_on_hand=Decimal('3.000'),
            reorder_level=Decimal('3.000'),
        )
        Product.objects.create(
            business=self.business,
            name='Archived Item',
            sku='ARCH-1',
            cost_price=Decimal('50.00'),
            selling_price=Decimal('100.00'),
            quantity_on_hand=Decimal('20.000'),
            is_archived=True,
        )
        self.other_product = Product.objects.create(
            business=self.other_business,
            name='Other Product',
            sku='OTHER-1',
            cost_price=Decimal('100.00'),
            selling_price=Decimal('200.00'),
            quantity_on_hand=Decimal('10.000'),
        )

        self.customer = Customer.objects.create(
            business=self.business,
            name='+Formula Customer',
        )

        self.old_sale = create_sale(
            business=self.business,
            customer=self.customer,
            items=[
                {
                    'product': self.coffee,
                    'quantity': Decimal('2.000'),
                    'unit_price': Decimal('10.00'),
                },
            ],
        )
        old_time = timezone.now() - timedelta(days=10)
        Sale.objects.filter(pk=self.old_sale.pk).update(created_at=old_time)

        self.recent_sale = create_sale(
            business=self.business,
            customer=None,
            items=[
                {
                    'product': self.coffee,
                    'quantity': Decimal('3.000'),
                    'unit_price': Decimal('11.00'),
                },
                {
                    'product': self.tea,
                    'quantity': Decimal('1.000'),
                    'unit_price': Decimal('8.50'),
                },
            ],
        )
        create_sale(
            business=self.other_business,
            customer=None,
            items=[
                {
                    'product': self.other_product,
                    'quantity': Decimal('5.000'),
                    'unit_price': Decimal('200.00'),
                },
            ],
        )

        # Updating catalog price later must not alter historical sales revenue.
        self.coffee.selling_price = Decimal('99.00')
        self.coffee.save(update_fields=['selling_price'])

        self.dashboard_url = reverse(
            'business-analytics-dashboard',
            kwargs={'business_id': self.business.pk},
        )
        self.inventory_report_url = reverse(
            'business-inventory-report',
            kwargs={'business_id': self.business.pk},
        )
        self.inventory_export_url = reverse(
            'business-inventory-report-export',
            kwargs={'business_id': self.business.pk},
        )
        self.sales_report_url = reverse(
            'business-sales-report',
            kwargs={'business_id': self.business.pk},
        )
        self.sales_export_url = reverse(
            'business-sales-report-export',
            kwargs={'business_id': self.business.pk},
        )
        self.client.force_authenticate(user=self.admin)

    def test_dashboard_computes_accurate_business_scoped_aggregations(self):
        # Remaining stock: Coffee 5.000 * 5.00 = 25.00; Tea 2.000 * 4.00 = 8.00 => 33.00
        # Sales revenue: (2*10.00) + (3*11.00) + (1*8.50) = 61.50
        response = self.client.get(self.dashboard_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_products'], 2)
        self.assertEqual(response.data['total_stock_value'], '33.00')
        self.assertEqual(response.data['low_stock_count'], 1)
        self.assertEqual(response.data['total_sales_revenue'], '61.50')
        self.assertEqual(response.data['total_sales_count'], 2)
        self.assertEqual(response.data['total_units_sold'], '6.000')
        self.assertEqual(
            [p['sku'] for p in response.data['top_selling_products']],
            ['COFFEE-1', 'TEA-1'],
        )
        self.assertEqual(
            response.data['top_selling_products'][0]['units_sold'],
            '5.000',
        )
        self.assertEqual(
            response.data['top_selling_products'][0]['revenue'],
            '53.00',
        )
        self.assertEqual(len(response.data['sales_by_date']), 2)
        self.assertEqual(
            response.data['low_stock_products'][0]['sku'],
            'TEA-1',
        )

    def test_dashboard_and_sales_report_support_date_filters_and_validate_inputs(self):
        today = timezone.localdate().isoformat()
        filtered_response = self.client.get(
            self.dashboard_url,
            {'start_date': today, 'end_date': today},
        )

        self.assertEqual(filtered_response.status_code, status.HTTP_200_OK)
        self.assertEqual(filtered_response.data['total_sales_revenue'], '41.50')
        self.assertEqual(filtered_response.data['total_sales_count'], 1)
        self.assertEqual(filtered_response.data['total_products'], 2)

        invalid_format = self.client.get(
            self.dashboard_url,
            {'start_date': 'not-a-date'},
        )
        inverted_range = self.client.get(
            self.sales_report_url,
            {'start_date': '2026-12-10', 'end_date': '2026-12-01'},
        )

        self.assertEqual(invalid_format.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('start_date', invalid_format.data)
        self.assertEqual(inverted_range.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('end_date', inverted_range.data)

    def test_inventory_report_and_csv_export_include_low_stock_filter_and_escape_formulas(self):
        report_response = self.client.get(
            self.inventory_report_url,
            {'low_stock_only': 'true'},
        )
        self.assertEqual(report_response.status_code, status.HTTP_200_OK)
        self.assertEqual(report_response.data['total_products'], 1)
        self.assertEqual(report_response.data['rows'][0]['sku'], 'TEA-1')

        csv_response = self.client.get(self.inventory_export_url)
        self.assertEqual(csv_response.status_code, status.HTTP_200_OK)
        self.assertTrue(csv_response['Content-Type'].startswith('text/csv'))
        self.assertIn(
            f'business-{self.business.pk}-inventory-report.csv',
            csv_response['Content-Disposition'],
        )
        parsed_rows = list(csv.reader(io.StringIO(csv_response.content.decode('utf-8'))))
        self.assertEqual(parsed_rows[0][0], 'Product ID')
        self.assertEqual(len(parsed_rows), 3)
        self.assertEqual(parsed_rows[1][1], "'=SUM(1,1) Green Tea")

    def test_sales_report_and_csv_export_return_period_data_and_escape_formulas(self):
        report_response = self.client.get(self.sales_report_url)
        self.assertEqual(report_response.status_code, status.HTTP_200_OK)
        self.assertEqual(report_response.data['total_sales_count'], 2)
        self.assertEqual(report_response.data['total_revenue'], '61.50')

        csv_response = self.client.get(self.sales_export_url)
        self.assertEqual(csv_response.status_code, status.HTTP_200_OK)
        self.assertTrue(csv_response['Content-Type'].startswith('text/csv'))
        parsed_rows = list(csv.reader(io.StringIO(csv_response.content.decode('utf-8'))))
        self.assertEqual(len(parsed_rows), 3)
        customer_values = {row[2] for row in parsed_rows[1:]}
        self.assertIn("'+Formula Customer", customer_values)
        self.assertIn('Walk-in / no customer', customer_values)

    def test_staff_outsider_and_anonymous_cannot_access_analytics_or_exports(self):
        endpoints = (
            self.dashboard_url,
            self.inventory_report_url,
            self.inventory_export_url,
            self.sales_report_url,
            self.sales_export_url,
        )
        for user in (self.staff, self.outsider, None):
            self.client.force_authenticate(user=user)
            for url in endpoints:
                with self.subTest(user=getattr(user, 'username', 'anon'), url=url):
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class DemandForecastTests(TestCase):
    def test_moving_average_forecast_with_known_sample_data(self):
        # 30 units sold across 30 days = 1.000/day -> 14-day forecast = 14.000
        # Current stock 5.000 + reorder level 3.000 -> target 17.000 -> reorder 12.000
        high_risk = calculate_product_forecast(
            total_sold_in_window=Decimal('30.000'),
            current_stock=Decimal('5.000'),
            reorder_level=Decimal('3.000'),
            lookback_days=30,
            forecast_days=14,
        )
        self.assertEqual(high_risk['avg_daily_demand'], Decimal('1.000'))
        self.assertEqual(high_risk['estimated_demand'], Decimal('14.000'))
        self.assertEqual(high_risk['projected_shortfall'], Decimal('9.000'))
        self.assertEqual(high_risk['days_of_stock_left'], Decimal('5.0'))
        self.assertEqual(high_risk['stockout_risk'], 'high')
        self.assertEqual(high_risk['recommended_reorder_qty'], Decimal('12.000'))

        # 15 units over 30 days = 0.500/day -> 10-day forecast = 5.000
        # Stock 8.000 covers demand (3.000 left), which hits reorder level 4.000 -> medium risk
        medium_risk = calculate_product_forecast(
            total_sold_in_window=Decimal('15.000'),
            current_stock=Decimal('8.000'),
            reorder_level=Decimal('4.000'),
            lookback_days=30,
            forecast_days=10,
        )
        self.assertEqual(medium_risk['avg_daily_demand'], Decimal('0.500'))
        self.assertEqual(medium_risk['estimated_demand'], Decimal('5.000'))
        self.assertEqual(medium_risk['projected_shortfall'], Decimal('0.000'))
        self.assertEqual(medium_risk['days_of_stock_left'], Decimal('16.0'))
        self.assertEqual(medium_risk['stockout_risk'], 'medium')
        self.assertEqual(medium_risk['recommended_reorder_qty'], Decimal('1.000'))

        # Zero recent demand and healthy stock above reorder level -> low risk, 0 reorder
        zero_sales = calculate_product_forecast(
            total_sold_in_window=Decimal('0.000'),
            current_stock=Decimal('10.000'),
            reorder_level=Decimal('2.000'),
            lookback_days=30,
            forecast_days=14,
        )
        self.assertEqual(zero_sales['avg_daily_demand'], Decimal('0.000'))
        self.assertEqual(zero_sales['estimated_demand'], Decimal('0.000'))
        self.assertIsNone(zero_sales['days_of_stock_left'])
        self.assertEqual(zero_sales['stockout_risk'], 'low')
        self.assertEqual(zero_sales['recommended_reorder_qty'], Decimal('0.000'))


class DemandForecastAPITests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username='forecast-admin')
        self.staff = user_model.objects.create_user(username='forecast-staff')
        self.outsider = user_model.objects.create_user(username='forecast-outsider')
        self.business = Business.objects.create(name='Forecast Store')
        self.other_business = Business.objects.create(name='Other Forecast Store')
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

        self.fast_mover = Product.objects.create(
            business=self.business,
            name='Espresso Beans',
            sku='ESP-1',
            quantity_on_hand=Decimal('25.000'),
            reorder_level=Decimal('5.000'),
        )
        self.steady_item = Product.objects.create(
            business=self.business,
            name='Paper Cups',
            sku='CUP-1',
            quantity_on_hand=Decimal('50.000'),
            reorder_level=Decimal('5.000'),
        )
        self.archived_item = Product.objects.create(
            business=self.business,
            name='Archived Syrup',
            sku='ARC-1',
            quantity_on_hand=Decimal('1.000'),
            is_archived=True,
        )
        self.other_product = Product.objects.create(
            business=self.other_business,
            name='Other Beans',
            sku='OTH-1',
            quantity_on_hand=Decimal('100.000'),
        )

        # 20 units sold within 10-day window -> remaining stock 5.000
        create_sale(
            business=self.business,
            customer=None,
            items=[{
                'product': self.fast_mover,
                'quantity': Decimal('20.000'),
                'unit_price': Decimal('10.00'),
            }],
        )
        # Sale 40 days ago must be excluded from a 10-day or 30-day lookback window
        old_sale = create_sale(
            business=self.business,
            customer=None,
            items=[{
                'product': self.steady_item,
                'quantity': Decimal('10.000'),
                'unit_price': Decimal('2.00'),
            }],
        )
        Sale.objects.filter(pk=old_sale.pk).update(
            created_at=timezone.now() - timedelta(days=40),
        )
        # Other business sale must not affect this business's forecast
        create_sale(
            business=self.other_business,
            customer=None,
            items=[{
                'product': self.other_product,
                'quantity': Decimal('50.000'),
                'unit_price': Decimal('10.00'),
            }],
        )

        self.forecast_url = reverse(
            'business-analytics-forecast',
            kwargs={'business_id': self.business.pk},
        )
        self.client.force_authenticate(user=self.admin)

    def test_forecast_endpoint_returns_advisory_recommendations_without_mutating_stock(self):
        self.fast_mover.refresh_from_db()
        movement_count_before = StockMovement.objects.count()
        stock_before = self.fast_mover.quantity_on_hand

        # 20 sold / 10 days = 2.000/day; 7-day forecast = 14.000
        # Current stock 5.000, reorder level 5.000 -> high risk, reorder = 14 + 5 - 5 = 14.000
        response = self.client.get(
            self.forecast_url,
            {'lookback_days': 10, 'forecast_days': 7},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['advisory_only'])
        self.assertEqual(response.data['method'], 'simple_moving_average')
        self.assertEqual(response.data['total_products'], 2)
        self.assertEqual(response.data['high_risk_count'], 1)
        self.assertEqual(response.data['products_needing_reorder'], 1)

        first_item = response.data['items'][0]
        self.assertEqual(first_item['sku'], 'ESP-1')
        self.assertEqual(first_item['sold_in_window'], '20.000')
        self.assertEqual(first_item['avg_daily_demand'], '2.000')
        self.assertEqual(first_item['estimated_demand'], '14.000')
        self.assertEqual(first_item['days_of_stock_left'], '2.5')
        self.assertEqual(first_item['stockout_risk'], 'high')
        self.assertEqual(first_item['recommended_reorder_qty'], '14.000')

        second_item = response.data['items'][1]
        self.assertEqual(second_item['sku'], 'CUP-1')
        self.assertEqual(second_item['sold_in_window'], '0.000')
        self.assertEqual(second_item['stockout_risk'], 'low')
        self.assertEqual(second_item['recommended_reorder_qty'], '0.000')

        self.fast_mover.refresh_from_db()
        self.assertEqual(self.fast_mover.quantity_on_hand, stock_before)
        self.assertEqual(StockMovement.objects.count(), movement_count_before)

    def test_forecast_validates_parameters_and_enforces_admin_access(self):
        invalid_lookback = self.client.get(
            self.forecast_url,
            {'lookback_days': 0},
        )
        invalid_horizon = self.client.get(
            self.forecast_url,
            {'forecast_days': 'abc'},
        )
        self.assertEqual(invalid_lookback.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('lookback_days', invalid_lookback.data)
        self.assertEqual(invalid_horizon.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('forecast_days', invalid_horizon.data)

        for user in (self.staff, self.outsider, None):
            self.client.force_authenticate(user=user)
            response = self.client.get(self.forecast_url)
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
