import csv
import io
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from accounts.models import Business, BusinessMembership
from customers.models import Customer
from inventory.models import Category, Product
from orders.models import Sale
from orders.services import create_sale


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
