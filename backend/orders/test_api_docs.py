from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class ApiDocumentationTests(APITestCase):
    def test_schema_endpoint_documents_purchase_and_sale_creation(self):
        response = self.client.get(reverse('schema'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('openapi', response.data)
        self.assertIn('paths', response.data)
        self.assertIn(
            '/api/businesses/{business_id}/purchases/',
            response.data['paths'],
        )
        self.assertIn(
            '/api/businesses/{business_id}/purchases/{id}/',
            response.data['paths'],
        )
        self.assertIn(
            '/api/businesses/{business_id}/sales/',
            response.data['paths'],
        )
        self.assertIn(
            '/api/businesses/{business_id}/sales/{id}/',
            response.data['paths'],
        )

    def test_swagger_ui_endpoint_is_accessible(self):
        response = self.client.get(reverse('swagger-ui'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response['Content-Type'].startswith('text/html'))
