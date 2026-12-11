from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from accounts.models import Business, BusinessMembership

from .models import Category, Product, StockMovement
from .serializers import CategorySerializer, ProductSerializer


class ProductPriceFieldTests(TestCase):
    def setUp(self):
        self.business = Business.objects.create(name='Price Test Business')

    def test_product_prices_default_to_zero(self):
        product = Product.objects.create(
            business=self.business,
            name='Default Price Product',
            sku='DEFAULT-PRICE',
        )

        self.assertEqual(product.cost_price, Decimal('0.00'))
        self.assertEqual(product.selling_price, Decimal('0.00'))

    def test_product_prices_are_saved_to_two_decimal_places(self):
        product = Product.objects.create(
            business=self.business,
            name='Priced Product',
            sku='PRICED',
            cost_price=Decimal('12.34'),
            selling_price=Decimal('18.99'),
        )
        product.refresh_from_db()

        self.assertEqual(product.cost_price, Decimal('12.34'))
        self.assertEqual(product.selling_price, Decimal('18.99'))


class InventorySerializerTests(TestCase):
    def setUp(self):
        self.business = Business.objects.create(name='Serializer Test Business')
        self.other_business = Business.objects.create(name='Other Test Business')
        self.category = Category.objects.create(
            business=self.business,
            name='Local Category',
        )
        self.other_category = Category.objects.create(
            business=self.other_business,
            name='Other Category',
        )

    def product_data(self, **overrides):
        data = {
            'category': self.category.pk,
            'name': 'Serializer Product',
            'sku': 'SERIALIZER-1',
            'cost_price': '1.25',
            'selling_price': '2.50',
        }
        data.update(overrides)
        return data

    def test_category_serializer_uses_business_from_context(self):
        serializer = CategorySerializer(
            data={'name': 'New Category'},
            context={'business': self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        category = serializer.save()

        self.assertEqual(category.business, self.business)

    def test_product_serializer_accepts_category_from_same_business(self):
        serializer = ProductSerializer(
            data=self.product_data(),
            context={'business': self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        product = serializer.save()

        self.assertEqual(product.business, self.business)
        self.assertEqual(product.category, self.category)

    def test_product_serializer_rejects_category_from_another_business(self):
        serializer = ProductSerializer(
            data=self.product_data(category=self.other_category.pk),
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('category', serializer.errors)

    def test_product_serializer_rejects_negative_prices(self):
        for field in ('cost_price', 'selling_price'):
            with self.subTest(field=field):
                serializer = ProductSerializer(
                    data=self.product_data(**{field: '-0.01'}),
                    context={'business': self.business},
                )

                self.assertFalse(serializer.is_valid())
                self.assertIn(field, serializer.errors)

    def test_product_serializer_rejects_client_supplied_business(self):
        serializer = ProductSerializer(
            data=self.product_data(business=self.other_business.pk),
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('business', serializer.errors)

    def test_product_serializer_requires_business_context(self):
        serializer = ProductSerializer(data=self.product_data())

        self.assertFalse(serializer.is_valid())
        self.assertIn('business', serializer.errors)

    def test_product_serializer_rejects_negative_reorder_level(self):
        serializer = ProductSerializer(
            data=self.product_data(reorder_level='-0.001'),
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('reorder_level', serializer.errors)

    def test_product_serializer_rejects_archived_category_assignment(self):
        archived_category = Category.objects.create(
            business=self.business,
            name='Archived Category',
            is_archived=True,
        )
        serializer = ProductSerializer(
            data=self.product_data(category=archived_category.pk),
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('category', serializer.errors)

        product = Product.objects.create(
            business=self.business,
            category=archived_category,
            name='Legacy Product',
            sku='LEGACY-1',
        )
        update_serializer = ProductSerializer(
            product,
            data={'name': 'Renamed Legacy Product'},
            partial=True,
            context={'business': self.business},
        )

        self.assertTrue(update_serializer.is_valid(), update_serializer.errors)


class InventoryViewSetTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username='inventory-admin')
        self.staff = user_model.objects.create_user(username='inventory-staff')
        self.outsider = user_model.objects.create_user(username='inventory-outsider')
        self.business = Business.objects.create(name='Inventory Business')
        self.other_business = Business.objects.create(name='Other Inventory Business')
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
        self.category = Category.objects.create(
            business=self.business,
            name='Beverages',
        )
        self.other_category = Category.objects.create(
            business=self.other_business,
            name='Other Beverages',
        )
        self.product = Product.objects.create(
            business=self.business,
            category=self.category,
            name='Milk',
            sku='MILK-01',
        )
        Product.objects.create(
            business=self.business,
            name='Bread',
            sku='BREAD-01',
        )
        self.other_product = Product.objects.create(
            business=self.other_business,
            category=self.other_category,
            name='Other Milk',
            sku='OTHER-MILK',
        )
        self.category_url = reverse(
            'business-category-list',
            kwargs={'business_id': self.business.pk},
        )
        self.product_url = reverse(
            'business-product-list',
            kwargs={'business_id': self.business.pk},
        )
        self.client.force_authenticate(user=self.staff)

    def test_inventory_lists_are_scoped_to_the_business(self):
        category_response = self.client.get(self.category_url)
        product_response = self.client.get(self.product_url)

        self.assertEqual(category_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [category['id'] for category in category_response.data['results']],
            [self.category.pk],
        )
        self.assertEqual(product_response.status_code, status.HTTP_200_OK)
        self.assertEqual(product_response.data['count'], 2)
        self.assertNotIn(
            'OTHER-MILK',
            [product['sku'] for product in product_response.data['results']],
        )

    def test_nonmember_cannot_access_business_inventory(self):
        self.client.force_authenticate(user=self.outsider)

        response = self.client.get(self.product_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_user_cannot_access_business_inventory(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.product_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_member_cannot_access_another_business_route(self):
        other_business_url = reverse(
            'business-product-list',
            kwargs={'business_id': self.other_business.pk},
        )

        response = self.client.get(other_business_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_product_from_another_business_is_not_retrievable_by_id(self):
        response = self.client.get(
            reverse(
                'business-product-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.other_product.pk,
                },
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_member_can_retrieve_category_and_product_details(self):
        category_response = self.client.get(
            reverse(
                'business-category-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.category.pk,
                },
            ),
        )
        product_response = self.client.get(
            reverse(
                'business-product-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.product.pk,
                },
            ),
        )

        self.assertEqual(category_response.status_code, status.HTTP_200_OK)
        self.assertEqual(category_response.data['id'], self.category.pk)
        self.assertEqual(product_response.status_code, status.HTTP_200_OK)
        self.assertEqual(product_response.data['id'], self.product.pk)

    def test_products_support_search_and_category_filtering(self):
        search_response = self.client.get(self.product_url, {'search': 'milk'})
        category_response = self.client.get(
            self.product_url,
            {'category': self.category.pk},
        )

        self.assertEqual(search_response.status_code, status.HTTP_200_OK)
        self.assertEqual(search_response.data['count'], 1)
        self.assertEqual(search_response.data['results'][0]['sku'], 'MILK-01')
        self.assertEqual(category_response.status_code, status.HTTP_200_OK)
        self.assertEqual(category_response.data['count'], 1)
        self.assertEqual(category_response.data['results'][0]['sku'], 'MILK-01')

    def test_categories_support_search(self):
        response = self.client.get(self.category_url, {'search': 'Beverages'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], self.category.pk)

    def test_invalid_category_filter_returns_bad_request(self):
        response = self.client.get(self.product_url, {'category': 'invalid'})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('category', response.data)

    def test_archived_records_are_hidden_by_default_and_filterable(self):
        archived_product = Product.objects.create(
            business=self.business,
            name='Archived Product',
            sku='ARCHIVED-01',
            is_archived=True,
        )

        default_response = self.client.get(self.product_url)
        archived_response = self.client.get(
            self.product_url,
            {'is_archived': 'true'},
        )
        invalid_response = self.client.get(
            self.product_url,
            {'is_archived': 'sometimes'},
        )

        self.assertEqual(default_response.data['count'], 2)
        self.assertEqual(archived_response.data['count'], 1)
        self.assertEqual(
            archived_response.data['results'][0]['id'],
            archived_product.pk,
        )
        self.assertEqual(invalid_response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_pagination_defaults_to_twenty_and_caps_page_size_at_one_hundred(self):
        Product.objects.bulk_create([
            Product(
                business=self.business,
                name=f'Paged Product {index}',
                sku=f'PAGED-{index}',
            )
            for index in range(101)
        ])

        default_response = self.client.get(self.product_url)
        capped_response = self.client.get(self.product_url, {'page_size': 200})

        self.assertEqual(default_response.data['count'], 103)
        self.assertEqual(len(default_response.data['results']), 20)
        self.assertEqual(capped_response.data['count'], 103)
        self.assertEqual(len(capped_response.data['results']), 100)

    def test_create_product_uses_business_from_url_not_request_body(self):
        response = self.client.post(
            self.product_url,
            {
                'name': 'Tea',
                'sku': 'TEA-01',
                'category': self.category.pk,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        product = Product.objects.get(sku='TEA-01')
        self.assertEqual(product.business, self.business)
        self.assertEqual(
            Decimal(str(response.data['quantity_on_hand'])),
            Decimal('0.000'),
        )

    def test_create_category_uses_business_from_url(self):
        response = self.client.post(
            self.category_url,
            {'name': 'Snacks'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        category = Category.objects.get(name='Snacks')
        self.assertEqual(category.business, self.business)

    def test_member_can_update_category(self):
        response = self.client.patch(
            reverse(
                'business-category-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.category.pk,
                },
            ),
            {'name': 'Soft Drinks'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.category.refresh_from_db()
        self.assertEqual(self.category.name, 'Soft Drinks')

    def test_member_can_update_product(self):
        response = self.client.patch(
            reverse(
                'business-product-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.product.pk,
                },
            ),
            {'name': 'Whole Milk'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, 'Whole Milk')

    def test_product_api_rejects_negative_price(self):
        response = self.client.post(
            self.product_url,
            {
                'name': 'Invalid Price Product',
                'sku': 'INVALID-PRICE',
                'cost_price': '-0.01',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('cost_price', response.data)
        self.assertFalse(
            Product.objects.filter(sku='INVALID-PRICE').exists(),
        )

    def test_product_api_rejects_category_from_another_business(self):
        response = self.client.post(
            self.product_url,
            {
                'name': 'Cross-Business Product',
                'sku': 'CROSS-BUSINESS',
                'category': self.other_category.pk,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('category', response.data)
        self.assertFalse(
            Product.objects.filter(sku='CROSS-BUSINESS').exists(),
        )

    def test_product_api_rejects_client_supplied_business(self):
        response = self.client.post(
            self.product_url,
            {
                'name': 'Forged Business Product',
                'sku': 'FORGED-BUSINESS',
                'business': self.other_business.pk,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('business', response.data)
        self.assertFalse(
            Product.objects.filter(sku='FORGED-BUSINESS').exists(),
        )

    def test_product_api_rejects_client_supplied_stock_quantity(self):
        create_response = self.client.post(
            self.product_url,
            {
                'name': 'Forged Stock Product',
                'sku': 'FORGED-STOCK',
                'quantity_on_hand': '4.000',
            },
            format='json',
        )
        update_response = self.client.patch(
            reverse(
                'business-product-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.product.pk,
                },
            ),
            {'quantity_on_hand': '4.000'},
            format='json',
        )

        self.assertEqual(create_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('quantity_on_hand', create_response.data)
        self.assertEqual(update_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('quantity_on_hand', update_response.data)
        self.assertFalse(Product.objects.filter(sku='FORGED-STOCK').exists())
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_on_hand, Decimal('0.000'))
        self.assertFalse(StockMovement.objects.exists())

    def test_admin_can_archive_category_without_deleting_it(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(
            reverse(
                'business-category-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.category.pk,
                },
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.category.refresh_from_db()
        self.assertTrue(self.category.is_archived)

    def test_staff_cannot_archive_but_admin_can_and_delete_is_soft(self):
        self.client.force_authenticate(user=self.staff)
        staff_response = self.client.delete(
            reverse(
                'business-product-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.product.pk,
                },
            ),
        )
        self.assertEqual(staff_response.status_code, status.HTTP_403_FORBIDDEN)
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_archived)

        self.client.force_authenticate(user=self.admin)
        admin_response = self.client.delete(
            reverse(
                'business-product-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.product.pk,
                },
            ),
        )

        self.assertEqual(admin_response.status_code, status.HTTP_204_NO_CONTENT)
        self.product.refresh_from_db()
        self.assertTrue(self.product.is_archived)

    def test_product_api_rejects_duplicate_sku_within_same_business(self):
        duplicate_response = self.client.post(
            self.product_url,
            {
                'name': 'Duplicate Milk',
                'sku': 'MILK-01',
            },
            format='json',
        )
        same_sku_update_response = self.client.patch(
            reverse(
                'business-product-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.product.pk,
                },
            ),
            {'sku': 'MILK-01', 'name': 'Fresh Milk'},
            format='json',
        )
        cross_business_response = self.client.post(
            self.product_url,
            {
                'name': 'Matching Other SKU',
                'sku': 'OTHER-MILK',
            },
            format='json',
        )

        self.assertEqual(
            duplicate_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('sku', duplicate_response.data)
        self.assertEqual(
            same_sku_update_response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            cross_business_response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_category_api_rejects_non_object_json_payload(self):
        response = self.client.post(
            self.category_url,
            ['not-an-object'],
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
