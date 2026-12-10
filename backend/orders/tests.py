from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection, connections
from django.test import TransactionTestCase
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APIClient, APITestCase

from accounts.models import Business, BusinessMembership
from customers.models import Customer
from inventory.models import Product, StockMovement
from suppliers.models import Supplier

from .models import Purchase, PurchaseItem, Sale, SaleItem
from .services import _record_stock_movement, create_purchase, create_sale


class OrderCreationAPITests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.staff = user_model.objects.create_user(username='orders-staff')
        self.business = Business.objects.create(name='Orders Business')
        self.other_business = Business.objects.create(name='Other Orders Business')
        BusinessMembership.objects.create(
            user=self.staff,
            business=self.business,
            role=BusinessMembership.Role.STAFF,
        )
        self.supplier = Supplier.objects.create(
            business=self.business,
            name='Local Supplier',
        )
        self.other_supplier = Supplier.objects.create(
            business=self.other_business,
            name='Other Supplier',
        )
        self.customer = Customer.objects.create(
            business=self.business,
            name='Local Customer',
        )
        self.other_customer = Customer.objects.create(
            business=self.other_business,
            name='Other Customer',
        )
        self.product = Product.objects.create(
            business=self.business,
            name='Milk',
            sku='MILK-01',
            quantity_on_hand=Decimal('0.000'),
        )
        self.other_product = Product.objects.create(
            business=self.other_business,
            name='Other Milk',
            sku='OTHER-MILK',
            quantity_on_hand=Decimal('5.000'),
        )
        self.purchase_url = reverse(
            'business-purchase-list',
            kwargs={'business_id': self.business.pk},
        )
        self.sale_url = reverse(
            'business-sale-list',
            kwargs={'business_id': self.business.pk},
        )
        self.client.force_authenticate(user=self.staff)

    def test_purchase_increases_stock_and_records_cost_snapshot_and_movement(self):
        response = self.client.post(
            self.purchase_url,
            {
                'supplier': self.supplier.pk,
                'items': [{
                    'product': self.product.pk,
                    'quantity': '2.500',
                    'unit_cost': '3.25',
                }],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        purchase = Purchase.objects.get()
        purchase_item = PurchaseItem.objects.get(purchase=purchase)
        movement = StockMovement.objects.get(purchase_item=purchase_item)
        self.product.refresh_from_db()
        self.assertEqual(purchase.business, self.business)
        self.assertEqual(purchase.supplier, self.supplier)
        self.assertEqual(purchase_item.unit_cost, Decimal('3.25'))
        self.assertEqual(self.product.quantity_on_hand, Decimal('2.500'))
        self.assertEqual(movement.business, self.business)
        self.assertEqual(movement.quantity_delta, Decimal('2.500'))
        self.assertIsNone(movement.sale_item_id)
        self.assertEqual(response.data['id'], purchase.pk)
        self.assertEqual(response.data['business'], self.business.pk)
        self.assertEqual(response.data['supplier'], self.supplier.pk)
        self.assertEqual(response.data['items'][0]['product'], self.product.pk)
        self.assertEqual(
            Decimal(str(response.data['items'][0]['quantity'])),
            Decimal('2.500'),
        )
        self.assertEqual(
            Decimal(str(response.data['items'][0]['unit_cost'])),
            Decimal('3.25'),
        )

    def test_purchase_records_multiple_items_and_updates_each_product(self):
        second_product = Product.objects.create(
            business=self.business,
            name='Second Milk',
            sku='MILK-02',
            quantity_on_hand=Decimal('1.000'),
        )

        response = self.client.post(
            self.purchase_url,
            {
                'items': [
                    {
                        'product': self.product.pk,
                        'quantity': '2.000',
                        'unit_cost': '1.25',
                    },
                    {
                        'product': second_product.pk,
                        'quantity': '4.000',
                        'unit_cost': '3.50',
                    },
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        purchase = Purchase.objects.get(pk=response.data['id'])
        self.assertEqual(purchase.items.count(), 2)
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('2.000'))
        self.assertEqual(second_product.quantity_on_hand, Decimal('5.000'))
        self.assertEqual(
            StockMovement.objects.filter(purchase_item__purchase=purchase).count(),
            2,
        )

    def test_sale_decreases_stock_and_records_price_snapshot_and_movement(self):
        self.product.quantity_on_hand = Decimal('4.000')
        self.product.save(update_fields=['quantity_on_hand'])

        response = self.client.post(
            self.sale_url,
            {
                'customer': self.customer.pk,
                'items': [{
                    'product': self.product.pk,
                    'quantity': '1.250',
                    'unit_price': '5.75',
                }],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        sale = Sale.objects.get()
        sale_item = SaleItem.objects.get(sale=sale)
        movement = StockMovement.objects.get(sale_item=sale_item)
        self.product.refresh_from_db()
        self.assertEqual(sale.business, self.business)
        self.assertEqual(sale.customer, self.customer)
        self.assertEqual(sale_item.unit_price, Decimal('5.75'))
        self.assertEqual(self.product.quantity_on_hand, Decimal('2.750'))
        self.assertEqual(movement.business, self.business)
        self.assertEqual(movement.quantity_delta, Decimal('-1.250'))
        self.assertIsNone(movement.purchase_item_id)
        self.assertEqual(response.data['id'], sale.pk)
        self.assertEqual(response.data['business'], self.business.pk)
        self.assertEqual(response.data['customer'], self.customer.pk)
        self.assertEqual(response.data['items'][0]['product'], self.product.pk)
        self.assertEqual(
            Decimal(str(response.data['items'][0]['quantity'])),
            Decimal('1.250'),
        )
        self.assertEqual(
            Decimal(str(response.data['items'][0]['unit_price'])),
            Decimal('5.75'),
        )

    def test_empty_items_and_nonpositive_quantities_are_rejected(self):
        empty_purchase = self.client.post(
            self.purchase_url,
            {'items': []},
            format='json',
        )
        empty_sale = self.client.post(
            self.sale_url,
            {'items': []},
            format='json',
        )
        zero_quantity_sale = self.client.post(
            self.sale_url,
            {
                'items': [{
                    'product': self.product.pk,
                    'quantity': '0',
                    'unit_price': '1.00',
                }],
            },
            format='json',
        )
        zero_quantity_purchase = self.client.post(
            self.purchase_url,
            {
                'items': [{
                    'product': self.product.pk,
                    'quantity': '0',
                    'unit_cost': '1.00',
                }],
            },
            format='json',
        )

        self.assertEqual(empty_purchase.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(empty_sale.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            zero_quantity_sale.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            zero_quantity_purchase.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertFalse(Purchase.objects.exists())
        self.assertFalse(Sale.objects.exists())
        self.assertFalse(StockMovement.objects.exists())

    def test_sale_requires_client_submitted_unit_price(self):
        response = self.client.post(
            self.sale_url,
            {
                'items': [{
                    'product': self.product.pk,
                    'quantity': '1.000',
                }],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('unit_price', response.data['items'][0])
        self.assertFalse(Sale.objects.exists())

    def test_negative_prices_and_invalid_product_ids_are_rejected(self):
        invalid_requests = (
            (
                self.purchase_url,
                {
                    'items': [{
                        'product': self.product.pk,
                        'quantity': '1.000',
                        'unit_cost': '-0.01',
                    }],
                },
                'unit_cost',
            ),
            (
                self.sale_url,
                {
                    'items': [{
                        'product': self.product.pk,
                        'quantity': '1.000',
                        'unit_price': '-0.01',
                    }],
                },
                'unit_price',
            ),
            (
                self.sale_url,
                {
                    'items': [{
                        'product': 99999999,
                        'quantity': '1.000',
                        'unit_price': '1.00',
                    }],
                },
                'product',
            ),
        )

        for url, payload, field in invalid_requests:
            with self.subTest(field=field):
                response = self.client.post(url, payload, format='json')

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data['items'][0])

        self.assertFalse(Purchase.objects.exists())
        self.assertFalse(PurchaseItem.objects.exists())
        self.assertFalse(Sale.objects.exists())
        self.assertFalse(SaleItem.objects.exists())
        self.assertFalse(StockMovement.objects.exists())

    def test_cross_business_supplier_customer_and_products_are_rejected(self):
        payloads = (
            (
                self.purchase_url,
                {
                    'supplier': self.other_supplier.pk,
                    'items': [{
                        'product': self.product.pk,
                        'quantity': '1.000',
                        'unit_cost': '2.00',
                    }],
                },
                'supplier',
            ),
            (
                self.purchase_url,
                {
                    'supplier': self.supplier.pk,
                    'items': [{
                        'product': self.other_product.pk,
                        'quantity': '1.000',
                        'unit_cost': '2.00',
                    }],
                },
                'product',
            ),
            (
                self.sale_url,
                {
                    'customer': self.other_customer.pk,
                    'items': [{
                        'product': self.product.pk,
                        'quantity': '1.000',
                        'unit_price': '3.00',
                    }],
                },
                'customer',
            ),
            (
                self.sale_url,
                {
                    'customer': self.customer.pk,
                    'items': [{
                        'product': self.other_product.pk,
                        'quantity': '1.000',
                        'unit_price': '3.00',
                    }],
                },
                'product',
            ),
        )

        for url, payload, field in payloads:
            with self.subTest(field=field, payload=payload):
                response = self.client.post(url, payload, format='json')

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                if field == 'product':
                    self.assertIn(field, response.data['items'][0])
                else:
                    self.assertIn(field, response.data)

        self.assertFalse(Purchase.objects.exists())
        self.assertFalse(PurchaseItem.objects.exists())
        self.assertFalse(Sale.objects.exists())
        self.assertFalse(SaleItem.objects.exists())
        self.assertFalse(StockMovement.objects.exists())

    def test_archived_products_are_rejected(self):
        archived_product = Product.objects.create(
            business=self.business,
            name='Archived Milk',
            sku='ARCHIVED-MILK',
            is_archived=True,
        )

        for url, item in (
            (self.purchase_url, {'unit_cost': '1.00'}),
            (self.sale_url, {'unit_price': '1.00'}),
        ):
            with self.subTest(url=url):
                response = self.client.post(
                    url,
                    {
                        'items': [{
                            'product': archived_product.pk,
                            'quantity': '1.000',
                            **item,
                        }],
                    },
                    format='json',
                )

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Purchase.objects.exists())
        self.assertFalse(Sale.objects.exists())
        self.assertFalse(StockMovement.objects.exists())

    def test_unauthenticated_user_cannot_create_a_sale(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.sale_url,
            {
                'items': [{
                    'product': self.product.pk,
                    'quantity': '1.000',
                    'unit_price': '1.00',
                }],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Sale.objects.exists())

    def test_member_cannot_create_transaction_in_another_business_route(self):
        other_business_url = reverse(
            'business-sale-list',
            kwargs={'business_id': self.other_business.pk},
        )

        response = self.client.post(
            other_business_url,
            {
                'items': [{
                    'product': self.other_product.pk,
                    'quantity': '1.000',
                    'unit_price': '3.00',
                }],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Sale.objects.exists())

    def test_client_cannot_select_transaction_business(self):
        purchase_response = self.client.post(
            self.purchase_url,
            {
                'business': self.other_business.pk,
                'items': [{
                    'product': self.product.pk,
                    'quantity': '1.000',
                    'unit_cost': '2.00',
                }],
            },
            format='json',
        )
        sale_response = self.client.post(
            self.sale_url,
            {
                'business': self.other_business.pk,
                'items': [{
                    'product': self.product.pk,
                    'quantity': '1.000',
                    'unit_price': '3.00',
                }],
            },
            format='json',
        )

        self.assertEqual(
            purchase_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('business', purchase_response.data)
        self.assertEqual(sale_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('business', sale_response.data)
        self.assertFalse(Purchase.objects.exists())
        self.assertFalse(Sale.objects.exists())

    def test_oversell_rejects_all_lines_for_a_duplicate_product(self):
        self.product.quantity_on_hand = Decimal('3.000')
        self.product.save(update_fields=['quantity_on_hand'])

        response = self.client.post(
            self.sale_url,
            {
                'items': [
                    {
                        'product': self.product.pk,
                        'quantity': '2.000',
                        'unit_price': '3.00',
                    },
                    {
                        'product': self.product.pk,
                        'quantity': '1.001',
                        'unit_price': '3.50',
                    },
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('3.000'))
        self.assertFalse(Sale.objects.exists())
        self.assertFalse(SaleItem.objects.exists())
        self.assertFalse(StockMovement.objects.exists())

    def test_purchase_rolls_back_after_failure_midway_through_items(self):
        second_product = Product.objects.create(
            business=self.business,
            name='Bread',
            sku='BREAD-01',
            quantity_on_hand=Decimal('0.000'),
        )
        record_movement = _record_stock_movement
        movement_calls = 0

        def fail_on_second_movement(**kwargs):
            nonlocal movement_calls
            movement_calls += 1
            if movement_calls == 2:
                raise RuntimeError('Injected movement failure.')
            return record_movement(**kwargs)

        with patch(
            'orders.services._record_stock_movement',
            side_effect=fail_on_second_movement,
        ):
            with self.assertRaises(RuntimeError):
                create_purchase(
                    business=self.business,
                    supplier=self.supplier,
                    items=[
                        {
                            'product': self.product,
                            'quantity': Decimal('2.000'),
                            'unit_cost': Decimal('1.00'),
                        },
                        {
                            'product': second_product,
                            'quantity': Decimal('3.000'),
                            'unit_cost': Decimal('2.00'),
                        },
                    ],
                )

        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('0.000'))
        self.assertEqual(second_product.quantity_on_hand, Decimal('0.000'))
        self.assertFalse(Purchase.objects.exists())
        self.assertFalse(PurchaseItem.objects.exists())
        self.assertFalse(StockMovement.objects.exists())

    def test_sale_rolls_back_after_failure_midway_through_items(self):
        second_product = Product.objects.create(
            business=self.business,
            name='Bread',
            sku='BREAD-01',
            quantity_on_hand=Decimal('4.000'),
        )
        self.product.quantity_on_hand = Decimal('4.000')
        self.product.save(update_fields=['quantity_on_hand'])
        record_movement = _record_stock_movement
        movement_calls = 0

        def fail_on_second_movement(**kwargs):
            nonlocal movement_calls
            movement_calls += 1
            if movement_calls == 2:
                raise RuntimeError('Injected movement failure.')
            return record_movement(**kwargs)

        with patch(
            'orders.services._record_stock_movement',
            side_effect=fail_on_second_movement,
        ):
            with self.assertRaises(RuntimeError):
                create_sale(
                    business=self.business,
                    customer=self.customer,
                    items=[
                        {
                            'product': self.product,
                            'quantity': Decimal('2.000'),
                            'unit_price': Decimal('3.00'),
                        },
                        {
                            'product': second_product,
                            'quantity': Decimal('1.000'),
                            'unit_price': Decimal('4.00'),
                        },
                    ],
                )

        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('4.000'))
        self.assertEqual(second_product.quantity_on_hand, Decimal('4.000'))
        self.assertFalse(Sale.objects.exists())
        self.assertFalse(SaleItem.objects.exists())
        self.assertFalse(StockMovement.objects.exists())


@skipUnless(
    connection.vendor == 'postgresql',
    'Concurrent row-lock behavior must be tested on PostgreSQL.',
)
class ConcurrentSaleTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        user_model = get_user_model()
        self.users = [
            user_model.objects.create_user(username='concurrent-staff-1'),
            user_model.objects.create_user(username='concurrent-staff-2'),
        ]
        self.business = Business.objects.create(name='Concurrent Sales Business')
        for user in self.users:
            BusinessMembership.objects.create(
                user=user,
                business=self.business,
                role=BusinessMembership.Role.STAFF,
            )
        self.product = Product.objects.create(
            business=self.business,
            name='Last Unit',
            sku='LAST-UNIT',
            quantity_on_hand=Decimal('1.000'),
        )
        self.sale_url = reverse(
            'business-sale-list',
            kwargs={'business_id': self.business.pk},
        )
        self.payload = {
            'items': [{
                'product': self.product.pk,
                'quantity': '1.000',
                'unit_price': '4.00',
            }],
        }
        self.start_barrier = Barrier(2)

    def submit_sale(self, user_id):
        close_old_connections()
        try:
            user = get_user_model().objects.get(pk=user_id)
            with connections['default'].cursor() as cursor:
                cursor.execute('SELECT pg_backend_pid()')
                backend_pid = cursor.fetchone()[0]

            self.start_barrier.wait(timeout=10)
            client = APIClient()
            client.force_authenticate(user=user)
            response = client.post(self.sale_url, self.payload, format='json')
            return response.status_code, backend_pid
        finally:
            connections['default'].close()

    def test_two_connections_cannot_sell_the_same_last_unit(self):
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(self.submit_sale, user.pk)
                for user in self.users
            ]
            results = [future.result(timeout=30) for future in futures]

        statuses = sorted(result[0] for result in results)
        backend_pids = {result[1] for result in results}
        self.assertEqual(statuses, [
            status.HTTP_201_CREATED,
            status.HTTP_400_BAD_REQUEST,
        ])
        self.assertEqual(len(backend_pids), 2)

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('0.000'))
        self.assertEqual(Sale.objects.count(), 1)
        self.assertEqual(SaleItem.objects.count(), 1)
        self.assertEqual(
            StockMovement.objects.filter(sale_item__isnull=False).count(),
            1,
        )
