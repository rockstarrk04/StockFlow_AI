from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TransactionTestCase, skipUnlessDBFeature
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APIClient, APITestCase

from accounts.models import Business, BusinessMembership
from customers.models import Customer
from inventory.models import Product, StockMovement
from suppliers.models import Supplier

from .models import Purchase, PurchaseItem, Sale, SaleItem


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
        self.product = Product.objects.create(
            business=self.business,
            name='Order Product',
            sku='ORDER-1',
            quantity_on_hand=Decimal('5.000'),
        )
        self.other_product = Product.objects.create(
            business=self.other_business,
            name='Other Order Product',
            sku='OTHER-ORDER-1',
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

    def purchase_payload(self, **overrides):
        payload = {
            'items': [{
                'product': self.product.pk,
                'quantity': '2.000',
                'unit_cost': '1.25',
            }],
        }
        payload.update(overrides)
        return payload

    def sale_payload(self, quantity='2.000', **overrides):
        payload = {
            'items': [{
                'product': self.product.pk,
                'quantity': quantity,
                'unit_price': '2.50',
            }],
        }
        payload.update(overrides)
        return payload

    def test_purchase_increases_stock_and_records_a_positive_movement(self):
        response = self.client.post(
            self.purchase_url,
            self.purchase_payload(),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        purchase = Purchase.objects.get(pk=response.data['id'])
        self.assertEqual(purchase.business, self.business)
        self.assertEqual(purchase.items.count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('7.000'))
        purchase_item = purchase.items.get()
        self.assertEqual(purchase_item.unit_cost, Decimal('1.25'))
        movement = StockMovement.objects.get(purchase_item=purchase_item)
        self.assertEqual(movement.quantity_delta, Decimal('2.000'))
        self.assertIsNone(movement.sale_item_id)

        self.product.cost_price = Decimal('19.99')
        self.product.save(update_fields=['cost_price', 'updated_at'])
        purchase_item.refresh_from_db()
        self.assertEqual(purchase_item.unit_cost, Decimal('1.25'))

    def test_purchase_records_multiple_items_and_updates_each_product(self):
        second_product = Product.objects.create(
            business=self.business,
            name='Second Order Product',
            sku='ORDER-2',
            quantity_on_hand=Decimal('1.000'),
        )
        payload = {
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
        }

        response = self.client.post(self.purchase_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        purchase = Purchase.objects.get(pk=response.data['id'])
        self.assertEqual(purchase.items.count(), 2)
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('7.000'))
        self.assertEqual(second_product.quantity_on_hand, Decimal('5.000'))
        purchase_movements = StockMovement.objects.filter(
            purchase_item__purchase=purchase,
        )
        self.assertEqual(purchase_movements.count(), 2)

    def test_sale_decreases_stock_and_records_a_negative_movement(self):
        response = self.client.post(
            self.sale_url,
            self.sale_payload(),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        sale = Sale.objects.get(pk=response.data['id'])
        self.assertEqual(sale.business, self.business)
        self.assertEqual(sale.items.count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('3.000'))
        sale_item = sale.items.get()
        self.assertEqual(sale_item.unit_price, Decimal('2.50'))
        movement = StockMovement.objects.get(sale_item=sale_item)
        self.assertEqual(movement.quantity_delta, Decimal('-2.000'))
        self.assertIsNone(movement.purchase_item_id)

        self.product.selling_price = Decimal('19.99')
        self.product.save(update_fields=['selling_price', 'updated_at'])
        sale_item.refresh_from_db()
        self.assertEqual(sale_item.unit_price, Decimal('2.50'))

    def test_sale_rejects_insufficient_stock_without_writing_any_records(self):
        response = self.client.post(
            self.sale_url,
            self.sale_payload(quantity='6.000'),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('5.000'))

    def test_duplicate_product_lines_are_combined_for_oversell_validation(self):
        payload = {
            'items': [
                {
                    'product': self.product.pk,
                    'quantity': '3.000',
                    'unit_price': '2.50',
                },
                {
                    'product': self.product.pk,
                    'quantity': '3.000',
                    'unit_price': '2.50',
                },
            ],
        }

        response = self.client.post(self.sale_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('5.000'))

    def test_cross_business_product_is_rejected(self):
        payload = self.sale_payload()
        payload['items'][0]['product'] = self.other_product.pk

        response = self.client.post(self.sale_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_empty_items_are_rejected(self):
        response = self.client.post(
            self.sale_url,
            {'items': []},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Sale.objects.count(), 0)

    def test_empty_purchase_items_are_rejected(self):
        response = self.client.post(
            self.purchase_url,
            {'items': []},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Purchase.objects.count(), 0)
        self.assertEqual(PurchaseItem.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_purchase_cost_and_sale_price_are_required(self):
        purchase_payload = self.purchase_payload()
        del purchase_payload['items'][0]['unit_cost']
        sale_payload = self.sale_payload()
        del sale_payload['items'][0]['unit_price']

        for url, payload in (
            (self.purchase_url, purchase_payload),
            (self.sale_url, sale_payload),
        ):
            with self.subTest(url=url):
                response = self.client.post(url, payload, format='json')

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertEqual(Purchase.objects.count(), 0)
                self.assertEqual(PurchaseItem.objects.count(), 0)
                self.assertEqual(Sale.objects.count(), 0)
                self.assertEqual(SaleItem.objects.count(), 0)
                self.assertEqual(StockMovement.objects.count(), 0)
                self.product.refresh_from_db()
                self.assertEqual(
                    self.product.quantity_on_hand,
                    Decimal('5.000'),
                )

    def test_zero_and_negative_quantities_are_rejected_before_writing(self):
        for quantity in ('0.000', '-1.000'):
            with self.subTest(quantity=quantity):
                purchase_payload = self.purchase_payload()
                purchase_payload['items'][0]['quantity'] = quantity
                sale_payload = self.sale_payload(quantity=quantity)

                for url, payload in (
                    (self.purchase_url, purchase_payload),
                    (self.sale_url, sale_payload),
                ):
                    with self.subTest(url=url):
                        response = self.client.post(
                            url,
                            payload,
                            format='json',
                        )

                        self.assertEqual(
                            response.status_code,
                            status.HTTP_400_BAD_REQUEST,
                        )
                        self.assertEqual(Purchase.objects.count(), 0)
                        self.assertEqual(PurchaseItem.objects.count(), 0)
                        self.assertEqual(Sale.objects.count(), 0)
                        self.assertEqual(SaleItem.objects.count(), 0)
                        self.assertEqual(StockMovement.objects.count(), 0)
                        self.product.refresh_from_db()
                        self.assertEqual(
                            self.product.quantity_on_hand,
                            Decimal('5.000'),
                        )

    def test_nonexistent_and_archived_products_are_rejected_before_writing(self):
        archived_product = Product.objects.create(
            business=self.business,
            name='Archived Order Product',
            sku='ARCHIVED-ORDER-1',
            is_archived=True,
        )
        nonexistent_product_id = (
            Product.objects.order_by('-pk').first().pk + 1
        )

        for product_id in (nonexistent_product_id, archived_product.pk):
            with self.subTest(product_id=product_id):
                purchase_payload = self.purchase_payload()
                purchase_payload['items'][0]['product'] = product_id
                sale_payload = self.sale_payload()
                sale_payload['items'][0]['product'] = product_id

                for url, payload in (
                    (self.purchase_url, purchase_payload),
                    (self.sale_url, sale_payload),
                ):
                    with self.subTest(url=url):
                        response = self.client.post(
                            url,
                            payload,
                            format='json',
                        )

                        self.assertEqual(
                            response.status_code,
                            status.HTTP_400_BAD_REQUEST,
                        )
                        self.assertEqual(Purchase.objects.count(), 0)
                        self.assertEqual(PurchaseItem.objects.count(), 0)
                        self.assertEqual(Sale.objects.count(), 0)
                        self.assertEqual(SaleItem.objects.count(), 0)
                        self.assertEqual(StockMovement.objects.count(), 0)
                        self.product.refresh_from_db()
                        self.assertEqual(
                            self.product.quantity_on_hand,
                            Decimal('5.000'),
                        )

    def test_supplier_from_another_business_is_rejected_before_writing(self):
        supplier = Supplier.objects.create(
            business=self.other_business,
            name='Other Business Supplier',
        )

        response = self.client.post(
            self.purchase_url,
            self.purchase_payload(supplier=supplier.pk),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Purchase.objects.count(), 0)
        self.assertEqual(PurchaseItem.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_customer_from_another_business_is_rejected_before_writing(self):
        customer = Customer.objects.create(
            business=self.other_business,
            name='Other Business Customer',
        )

        response = self.client.post(
            self.sale_url,
            self.sale_payload(customer=customer.pk),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_client_cannot_choose_the_business(self):
        payload = self.purchase_payload(business=self.other_business.pk)

        response = self.client.post(
            self.purchase_url,
            payload,
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Purchase.objects.count(), 0)

    def test_unauthenticated_user_cannot_create_a_sale(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.sale_url,
            self.sale_payload(),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Sale.objects.count(), 0)

    def test_failure_after_stock_update_rolls_back_purchase_and_movement(self):
        with patch(
            'orders.services.StockMovement.objects.create',
            side_effect=RuntimeError('injected movement failure'),
        ):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    self.purchase_url,
                    self.purchase_payload(),
                    format='json',
                )

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('5.000'))
        self.assertEqual(Purchase.objects.count(), 0)
        self.assertEqual(PurchaseItem.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_failure_after_stock_decrement_rolls_back_sale_and_movement(self):
        with patch(
            'orders.services.StockMovement.objects.create',
            side_effect=RuntimeError('injected movement failure'),
        ):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    self.sale_url,
                    self.sale_payload(),
                    format='json',
                )

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('5.000'))
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)


@skipUnlessDBFeature('has_select_for_update')
class ConcurrentSaleTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        user_model = get_user_model()
        self.staff = user_model.objects.create_user(username='concurrent-orders-staff')
        self.business = Business.objects.create(name='Concurrent Orders Business')
        BusinessMembership.objects.create(
            user=self.staff,
            business=self.business,
            role=BusinessMembership.Role.STAFF,
        )
        self.product = Product.objects.create(
            business=self.business,
            name='Limited Product',
            sku='LIMITED-1',
            quantity_on_hand=Decimal('5.000'),
        )
        self.sale_url = reverse(
            'business-sale-list',
            kwargs={'business_id': self.business.pk},
        )

    def test_concurrent_sales_cannot_sell_the_same_remaining_stock(self):
        barrier = Barrier(2)
        payload = {
            'items': [{
                'product': self.product.pk,
                'quantity': '4.000',
                'unit_price': '2.50',
            }],
        }

        def submit_sale():
            close_old_connections()
            client = APIClient()
            client.force_authenticate(user=self.staff)
            try:
                barrier.wait(timeout=10)
                response = client.post(self.sale_url, payload, format='json')
                return response.status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(lambda _: submit_sale(), range(2)))

        self.assertEqual(
            sorted(responses),
            [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST],
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('1.000'))
        self.assertEqual(Sale.objects.count(), 1)
        self.assertEqual(SaleItem.objects.count(), 1)
        self.assertEqual(StockMovement.objects.count(), 1)
