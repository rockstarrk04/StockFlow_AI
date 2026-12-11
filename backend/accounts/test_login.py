from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Business, BusinessMembership


class LoginAPITests(APITestCase):
    password = 'Violet-river-mirror-739!packet'

    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.user = get_user_model().objects.create_user(
            username='login-owner',
            email='owner@example.test',
            password=self.password,
        )
        self.business = Business.objects.create(name='Corner Market')
        BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role=BusinessMembership.Role.ADMIN,
        )
        self.login_url = reverse('accounts:login')
        self.logout_url = reverse('accounts:logout')
        self.current_session_url = reverse('accounts:current-session')

    def get_csrf_token(self):
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data['csrf_token']

    def login_client(self):
        csrf_token = self.get_csrf_token()
        response = self.client.post(
            self.login_url,
            {'username': 'login-owner', 'password': self.password},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data['csrf_token']

    def test_valid_login_establishes_session_and_returns_memberships(self):
        csrf_token = self.get_csrf_token()
        response = self.client.post(
            self.login_url,
            {'username': 'login-owner', 'password': self.password},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('sessionid', self.client.cookies)
        self.assertEqual(self.client.session['_auth_user_id'], str(self.user.pk))
        self.assertEqual(response.data['user']['id'], self.user.pk)
        self.assertEqual(
            response.data['memberships'],
            [{
                'business_id': self.business.pk,
                'business_name': self.business.name,
                'role': BusinessMembership.Role.ADMIN,
            }],
        )
        self.assertNotIn('password', response.data)
        self.assertNotIn('access', response.data)

    def test_current_session_returns_authenticated_user_and_memberships(self):
        self.login_client()
        second_business = Business.objects.create(name='Second Market')
        BusinessMembership.objects.create(
            user=self.user,
            business=second_business,
            role=BusinessMembership.Role.STAFF,
        )

        response = self.client.get(self.current_session_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data['user'],
            {
                'id': self.user.pk,
                'username': self.user.get_username(),
                'email': self.user.email,
            },
        )
        self.assertEqual(
            response.data['memberships'],
            [
                {
                    'business_id': self.business.pk,
                    'business_name': self.business.name,
                    'role': BusinessMembership.Role.ADMIN,
                },
                {
                    'business_id': second_business.pk,
                    'business_name': second_business.name,
                    'role': BusinessMembership.Role.STAFF,
                },
            ],
        )
        self.assertIsInstance(response.data['csrf_token'], str)
        self.assertTrue(response.data['csrf_token'])
        self.assertNotIn('password', response.data['user'])

    def test_current_session_rejects_anonymous_request(self):
        response = self.client.get(self.current_session_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_current_session_rejects_expired_session(self):
        self.login_client()
        session = self.client.session
        session.set_expiry(-1)
        session.save()

        response = self.client.get(self.current_session_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_credentials_return_generic_unauthorized_response(self):
        csrf_token = self.get_csrf_token()
        unknown_user_response = self.client.post(
            self.login_url,
            {'username': 'unknown-user', 'password': 'incorrect-password'},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        wrong_password_response = self.client.post(
            self.login_url,
            {'username': 'login-owner', 'password': 'incorrect-password'},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(
            unknown_user_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            wrong_password_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            unknown_user_response.data,
            {'detail': 'Invalid username or password.'},
        )
        self.assertEqual(
            unknown_user_response.data,
            wrong_password_response.data,
        )

    def test_inactive_user_cannot_log_in(self):
        self.user.is_active = False
        self.user.save(update_fields=['is_active'])
        csrf_token = self.get_csrf_token()
        response = self.client.post(
            self.login_url,
            {'username': 'login-owner', 'password': self.password},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            response.data,
            {'detail': 'Invalid username or password.'},
        )

    def test_login_requires_csrf_token(self):
        response = self.client.post(
            self.login_url,
            {'username': 'login-owner', 'password': self.password},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_logout_invalidates_current_session_and_clears_cookie(self):
        csrf_token = self.login_client()
        self.assertEqual(self.client.session['_auth_user_id'], str(self.user.pk))

        response = self.client.post(
            self.logout_url,
            {},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertIn('sessionid', response.cookies)
        self.assertEqual(response.cookies['sessionid'].value, '')
        current_session_response = self.client.get(self.current_session_url)
        self.assertEqual(
            current_session_response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_logout_requires_an_authenticated_session(self):
        csrf_token = self.get_csrf_token()
        response = self.client.post(
            self.logout_url,
            {},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_logout_rejects_missing_csrf_token_and_keeps_session(self):
        self.login_client()
        response = self.client.post(
            self.logout_url,
            {},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.session['_auth_user_id'], str(self.user.pk))
