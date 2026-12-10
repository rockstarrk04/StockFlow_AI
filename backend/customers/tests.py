from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from accounts.models import Business, BusinessMembership

from .models import Customer
from .serializers import CustomerSerializer


class CustomerSerializerTests(TestCase):
    def setUp(self):
        self.business = Business.objects.create(name='Customer Business')
        self.other_business = Business.objects.create(name='Other Business')

    def test_create_uses_business_from_context(self):
        serializer = CustomerSerializer(
            data={'name': 'Local Customer'},
            context={'business': self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        customer = serializer.save()

        self.assertEqual(customer.business, self.business)

    def test_client_cannot_supply_business(self):
        serializer = CustomerSerializer(
            data={
                'name': 'Forged Customer',
                'business': self.other_business.pk,
            },
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('business', serializer.errors)

    def test_name_is_required(self):
        serializer = CustomerSerializer(
            data={},
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('name', serializer.errors)

    def test_business_context_is_required(self):
        serializer = CustomerSerializer(data={'name': 'Missing Context Customer'})

        self.assertFalse(serializer.is_valid())
        self.assertIn('business', serializer.errors)

    def test_update_rejects_instance_from_another_business(self):
        customer = Customer.objects.create(
            business=self.other_business,
            name='Other Customer',
        )
        serializer = CustomerSerializer(
            customer,
            data={'name': 'Renamed Customer'},
            partial=True,
            context={'business': self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn('business', serializer.errors)


class CustomerViewSetTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username='customer-admin')
        self.staff = user_model.objects.create_user(username='customer-staff')
        self.outsider = user_model.objects.create_user(username='customer-outsider')
        self.business = Business.objects.create(name='Customer API Business')
        self.other_business = Business.objects.create(name='Other Customer Business')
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
        self.customer = Customer.objects.create(
            business=self.business,
            name='Northside Customer',
        )
        Customer.objects.create(
            business=self.business,
            name='Central Customer',
        )
        self.other_customer = Customer.objects.create(
            business=self.other_business,
            name='Other Business Customer',
        )
        self.list_url = reverse(
            'business-customer-list',
            kwargs={'business_id': self.business.pk},
        )
        self.client.force_authenticate(user=self.staff)

    def test_list_is_scoped_to_the_business(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertNotIn(
            self.other_customer.pk,
            [customer['id'] for customer in response.data['results']],
        )

    def test_search_matches_customer_name(self):
        response = self.client.get(self.list_url, {'search': 'northside'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], self.customer.pk)

    def test_archived_filter_hides_by_default_and_accepts_true_or_false(self):
        archived_customer = Customer.objects.create(
            business=self.business,
            name='Archived Customer',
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
            archived_customer.pk,
        )
        self.assertEqual(active_response.data['count'], 2)
        self.assertEqual(invalid_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('is_archived', invalid_response.data)

    def test_member_can_create_retrieve_and_update_customer(self):
        create_response = self.client.post(
            self.list_url,
            {'name': 'New Customer'},
            format='json',
        )

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        created_customer = Customer.objects.get(name='New Customer')
        self.assertEqual(created_customer.business, self.business)

        detail_url = reverse(
            'business-customer-detail',
            kwargs={
                'business_id': self.business.pk,
                'pk': created_customer.pk,
            },
        )
        retrieve_response = self.client.get(detail_url)
        update_response = self.client.patch(
            detail_url,
            {'name': 'Renamed Customer'},
            format='json',
        )

        self.assertEqual(retrieve_response.status_code, status.HTTP_200_OK)
        self.assertEqual(retrieve_response.data['id'], created_customer.pk)
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        created_customer.refresh_from_db()
        self.assertEqual(created_customer.name, 'Renamed Customer')

    def test_create_requires_name_and_rejects_client_business(self):
        missing_name_response = self.client.post(
            self.list_url,
            {},
            format='json',
        )
        supplied_business_response = self.client.post(
            self.list_url,
            {
                'name': 'Forged Customer',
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
        self.assertFalse(Customer.objects.filter(name='Forged Customer').exists())

    def test_customer_from_another_business_is_not_retrievable(self):
        response = self.client.get(
            reverse(
                'business-customer-detail',
                kwargs={
                    'business_id': self.business.pk,
                    'pk': self.other_customer.pk,
                },
            ),
        )
        other_business_response = self.client.get(
            reverse(
                'business-customer-list',
                kwargs={'business_id': self.other_business.pk},
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            other_business_response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_nonmember_and_anonymous_user_cannot_access_customers(self):
        self.client.force_authenticate(user=self.outsider)
        nonmember_response = self.client.get(self.list_url)
        self.client.force_authenticate(user=None)
        anonymous_response = self.client.get(self.list_url)

        self.assertEqual(nonmember_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(anonymous_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_cannot_archive_but_admin_can(self):
        detail_url = reverse(
            'business-customer-detail',
            kwargs={
                'business_id': self.business.pk,
                'pk': self.customer.pk,
            },
        )
        staff_response = self.client.delete(detail_url)

        self.assertEqual(staff_response.status_code, status.HTTP_403_FORBIDDEN)
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_archived)

        self.client.force_authenticate(user=self.admin)
        admin_response = self.client.delete(detail_url)

        self.assertEqual(admin_response.status_code, status.HTTP_204_NO_CONTENT)
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.is_archived)
