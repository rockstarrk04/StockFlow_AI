from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from .models import Business, BusinessMembership


class RegistrationAPITests(APITestCase):
    password = 'Violet-river-mirror-739!packet'

    def setUp(self):
        self.register_url = reverse('accounts:register')

    def registration_data(self, **overrides):
        data = {
            'username': 'new-owner',
            'email': 'owner@example.test',
            'password': self.password,
            'business_name': 'Corner Market',
        }
        data.update(overrides)
        return data

    def test_registration_creates_user_business_and_admin_membership(self):
        response = self.client.post(
            self.register_url,
            self.registration_data(),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = get_user_model().objects.get(username='new-owner')
        business = Business.objects.get(name='Corner Market')
        membership = BusinessMembership.objects.get(user=user, business=business)
        self.assertTrue(user.check_password(self.password))
        self.assertEqual(user.email, 'owner@example.test')
        self.assertEqual(membership.role, BusinessMembership.Role.ADMIN)
        self.assertEqual(
            response.data,
            {
                'user': {
                    'id': user.pk,
                    'username': user.get_username(),
                    'email': user.email,
                },
                'business': {
                    'id': business.pk,
                    'name': business.name,
                },
                'role': BusinessMembership.Role.ADMIN,
            },
        )
        self.assertNotIn('sessionid', self.client.cookies)

    def test_registration_rejects_client_supplied_business_and_role(self):
        other_business = Business.objects.create(name='Other Market')

        response = self.client.post(
            self.register_url,
            self.registration_data(
                business_id=other_business.pk,
                role=BusinessMembership.Role.STAFF,
            ),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('business_id', response.data)
        self.assertIn('role', response.data)
        self.assertEqual(get_user_model().objects.count(), 0)
        self.assertEqual(Business.objects.count(), 1)
        self.assertEqual(BusinessMembership.objects.count(), 0)

    def test_registration_rejects_weak_password_without_creating_records(self):
        response = self.client.post(
            self.register_url,
            self.registration_data(
                username='weak-owner',
                password='password',
            ),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.data)
        self.assertFalse(
            get_user_model().objects.filter(username='weak-owner').exists(),
        )
        self.assertFalse(Business.objects.filter(name='Corner Market').exists())
        self.assertEqual(BusinessMembership.objects.count(), 0)

    def test_registration_rejects_duplicate_username_without_creating_business(self):
        get_user_model().objects.create_user(
            username='new-owner',
            password='Existing-user-password-64!',
        )

        response = self.client.post(
            self.register_url,
            self.registration_data(),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertFalse(Business.objects.exists())
        self.assertFalse(BusinessMembership.objects.exists())

    def test_registration_rejects_missing_fields_and_invalid_email(self):
        invalid_requests = []
        for field in ('username', 'password', 'business_name'):
            data = self.registration_data()
            data.pop(field)
            invalid_requests.append((data, field))
        invalid_requests.append((
            self.registration_data(email='not-an-email'),
            'email',
        ))

        for data, field in invalid_requests:
            with self.subTest(field=field):
                response = self.client.post(
                    self.register_url,
                    data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)

        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(Business.objects.exists())
        self.assertFalse(BusinessMembership.objects.exists())
