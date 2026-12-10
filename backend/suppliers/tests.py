from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from accounts.models import Business, BusinessMembership

from .models import Supplier
from .serializers import SupplierSerializer


class SupplierSerializerTests(TestCase):
    def setUp(self):
        self.business = Business.objects.create(name='Supplier Business')
        self.other_business = Business.objects.create(name='Other Business')

    def test_create_uses_business_from_context(self):
        serializer = SupplierSerializer(
            data={'name': 'Local Supplier'},
            context={'business': self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        supplier = serializer.save()

        self.assertEqual(supplier.business, self.business)

    def test_client_cannot_supply_business(self):
        serializer = SupplierSerializer(
            data={
                'name': 'Forged Supplier',
                'business': self.other_business.pk,
            },
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('business', serializer.errors)

    def test_name_is_required(self):
        serializer = SupplierSerializer(
            data={},
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('name', serializer.errors)

    def test_business_context_is_required(self):
        serializer = SupplierSerializer(data={'name': 'Missing Context Supplier'})

        self.assertFalse(serializer.is_valid())
        self.assertIn('business', serializer.errors)

    def test_update_rejects_instance_from_another_business(self):
        supplier = Supplier.objects.create(
            business=self.other_business,
            name='Other Supplier',
        )
        serializer = SupplierSerializer(
            supplier,
            data={'name': 'Renamed Supplier'},
            partial=True,
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('business', serializer.errors)


class SupplierViewSetTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username='supplier-admin')
        self.staff = user_model.objects.create_user(username='supplier-staff')
        self.outsider = user_model.objects.create_user(username='supplier-outsider')
        self.business = Business.objects.create(name='Supplier API Business')
        self.other_business = Business.objects.create(name='Other Supplier Business')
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
        self.supplier = Supplier.objects.create(
            business=self.business,
            name='Northside Supply',
        )
        Supplier.objects.create(
            business=self.business,
            name='Central Wholesale',
        )
        self.other_supplier = Supplier.objects.create(
            business=self.other_business,
            name='Other Business Supply',
        )
        self.list_url = reverse(
            'business-supplier-list',
            kwargs={'business_id': self.business.pk},
        )
        self.client.force_authenticate(user=self.staff)

    def test_list_is_scoped_to_the_business(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertNotIn(
            self.other_supplier.pk,
            [supplier['id'] for supplier in response.data['results']],
        )

    def test_search_matches_supplier_name(self):
        response = self.client.get(self.list_url, {'search': 'northside'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], self.supplier.pk)

    def test_archived_filter_hides_by_default_and_accepts_true_or_false(self):
        archived_supplier = Supplier.objects.create(
            business=self.business,
            name='Archived Supply',
            is_archived=True,
        )

        default_response = self.client.get(self.list_url)
        archived_response = self.client.get(self.list_url, {'is_archived': 'true'})
        active_response = self.client.get(self.list_url, {'is_archived': 'false'})
        invalid_response = self.client.get(
            self.list_url,
            {'is_archived': 'sometimes'},
        )

        self.assertEqual(default_response.data['count'], 2)
        self.assertEqual(archived_response.data['count'], 1)
        self.assertEqual(
            archived_response.data['results'][0]['id'],
            archived_supplier.pk,
        )
        self.assertEqual(active_response.data['count'], 2)
        self.assertEqual(invalid_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('is_archived', invalid_response.data)

    def test_member_can_create_retrieve_and_update_supplier(self):
        create_response = self.client.post(
            self.list_url,
            {'name': 'New Supplier'},
            format='json',
        )

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        created_supplier = Supplier.objects.get(name='New Supplier')
        self.assertEqual(created_supplier.business, self.business)

        detail_url = reverse(
            'business-supplier-detail',
            kwargs={
                'business_id': self.business.pk,
                'pk': created_supplier.pk,
            },
        )
        retrieve_response = self.client.get(detail_url)
        update_response = self.client.patch(
            detail_url,
            {'name': 'Renamed Supplier'},
            format='json',
        )

        self.assertEqual(retrieve_response.status_code, status.HTTP_200_OK)
        self.assertEqual(retrieve_response.data['id'], created_supplier.pk)
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        created_supplier.refresh_from_db()
        self.assertEqual(created_supplier.name, 'Renamed Supplier')

    def test_create_requires_name_and_rejects_client_business(self):
        missing_name_response = self.client.post(
            self.list_url,
            {},
            format='json',
        )
        supplied_business_response = self.client.post(
            self.list_url,
            {
                'name': 'Forged Supplier',
                'business': self.other_business.pk,
            },
            format='json',
        )

        self.assertEqual(
            missing_name_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('name', missing_name_response.data)
        self.assertEqual(
            supplied_business_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('business', supplied_business_response.data)
        self.assertFalse(Supplier.objects.filter(name='Forged Supplier').exists())

    def test_supplier_from_another_business_is_not_retrievable(self):
        response = self.client.get(
            reverse(
                'business-supplier-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.other_supplier.pk,
                },
            ),
        )
        other_business_response = self.client.get(
            reverse(
                'business-supplier-list',
                kwargs={'business_id': self.other_business.pk},
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            other_business_response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_nonmember_and_anonymous_user_cannot_access_suppliers(self):
        self.client.force_authenticate(user=self.outsider)
        nonmember_response = self.client.get(self.list_url)
        self.client.force_authenticate(user=None)
        anonymous_response = self.client.get(self.list_url)

        self.assertEqual(nonmember_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(anonymous_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_cannot_archive_but_admin_can(self):
        detail_url = reverse(
            'business-supplier-detail',
            kwargs={
                'business_id': self.business.pk,
                'pk': self.supplier.pk,
            },
        )
        staff_response = self.client.delete(detail_url)

        self.assertEqual(staff_response.status_code, status.HTTP_403_FORBIDDEN)
        self.supplier.refresh_from_db()
        self.assertFalse(self.supplier.is_archived)

        self.client.force_authenticate(user=self.admin)
        admin_response = self.client.delete(detail_url)

        self.assertEqual(admin_response.status_code, status.HTTP_204_NO_CONTENT)
        self.supplier.refresh_from_db()
        self.assertTrue(self.supplier.is_archived)
