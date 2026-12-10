from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework import status
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from .models import Business, BusinessMembership
from .permissions import IsBusinessAdmin, IsBusinessMember


class MemberProtectedView(APIView):
    permission_classes = [IsBusinessMember]

    def get(self, request, business_id):
        return Response({'detail': 'Member access granted.'})


class AdminProtectedView(APIView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request, business_id):
        return Response({'detail': 'Admin access granted.'})


class BusinessPermissionTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username='business-admin')
        self.staff = user_model.objects.create_user(username='business-staff')
        self.outsider = user_model.objects.create_user(username='business-outsider')
        self.business = Business.objects.create(name='Corner Market')
        self.other_business = Business.objects.create(name='Other Market')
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
        self.factory = APIRequestFactory()

    def make_request(self, view, user, business_id=None):
        request = self.factory.get('/')
        if user is None:
            request.user = AnonymousUser()
        else:
            force_authenticate(request, user=user)

        kwargs = {}
        if business_id is not None:
            kwargs['business_id'] = business_id
        return view(request, **kwargs)

    def test_anonymous_request_is_rejected(self):
        response = self.make_request(
            MemberProtectedView.as_view(),
            None,
            self.business.pk,
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_without_business_membership_is_rejected(self):
        response = self.make_request(
            MemberProtectedView.as_view(),
            self.outsider,
            self.business.pk,
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_membership_in_another_business_does_not_grant_access(self):
        response = self.make_request(
            MemberProtectedView.as_view(),
            self.staff,
            self.other_business.pk,
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_access_member_operation_but_not_admin_operation(self):
        member_response = self.make_request(
            MemberProtectedView.as_view(),
            self.staff,
            self.business.pk,
        )
        admin_response = self.make_request(
            AdminProtectedView.as_view(),
            self.staff,
            self.business.pk,
        )

        self.assertEqual(member_response.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_access_admin_operation(self):
        response = self.make_request(
            AdminProtectedView.as_view(),
            self.admin,
            self.business.pk,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_access_member_operation(self):
        response = self.make_request(
            MemberProtectedView.as_view(),
            self.admin,
            self.business.pk,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_missing_business_id_is_rejected(self):
        response = self.make_request(MemberProtectedView.as_view(), self.admin)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
