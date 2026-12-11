from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import LoginSerializer, RegistrationSerializer


USER_RESPONSE_SCHEMA = inline_serializer(
    name='AccountUserResponse',
    fields={
        'id': serializers.IntegerField(),
        'username': serializers.CharField(),
        'email': serializers.EmailField(),
    },
)
REGISTRATION_RESPONSE_SCHEMA = inline_serializer(
    name='RegistrationResponse',
    fields={
        'user': USER_RESPONSE_SCHEMA,
        'business': inline_serializer(
            name='RegisteredBusinessResponse',
            fields={
                'id': serializers.IntegerField(),
                'name': serializers.CharField(),
            },
        ),
        'role': serializers.ChoiceField(choices=['admin']),
    },
)
AUTHENTICATED_SESSION_RESPONSE_SCHEMA = inline_serializer(
    name='AuthenticatedSessionResponse',
    fields={
        'user': USER_RESPONSE_SCHEMA,
        'memberships': inline_serializer(
            name='AccountMembershipResponse',
            fields={
                'business_id': serializers.IntegerField(),
                'business_name': serializers.CharField(),
                'role': serializers.ChoiceField(choices=['admin', 'staff']),
            },
            many=True,
        ),
        'csrf_token': serializers.CharField(),
    },
)
CSRF_RESPONSE_SCHEMA = inline_serializer(
    name='CsrfTokenResponse',
    fields={'csrf_token': serializers.CharField()},
)


def _build_authenticated_session_response(user, request):
    memberships = user.business_memberships.select_related('business').order_by(
        'business_id'
    )
    return {
        'user': {
            'id': user.pk,
            'username': user.get_username(),
            'email': user.email,
        },
        'memberships': [
            {
                'business_id': membership.business_id,
                'business_name': membership.business.name,
                'role': membership.role,
            }
            for membership in memberships
        ],
        'csrf_token': get_token(request),
    }


@extend_schema_view(
    post=extend_schema(
        request=RegistrationSerializer,
        responses={201: REGISTRATION_RESPONSE_SCHEMA},
    ),
)
class RegistrationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = serializer.save()

        return Response(
            {
                'user': {
                    'id': membership.user.pk,
                    'username': membership.user.get_username(),
                    'email': membership.user.email,
                },
                'business': {
                    'id': membership.business.pk,
                    'name': membership.business.name,
                },
                'role': membership.role,
            },
            status=status.HTTP_201_CREATED,
        )


@method_decorator(csrf_protect, name='dispatch')
@extend_schema_view(
    get=extend_schema(
        request=None,
        responses={200: CSRF_RESPONSE_SCHEMA},
    ),
    post=extend_schema(
        request=LoginSerializer,
        responses={200: AUTHENTICATED_SESSION_RESPONSE_SCHEMA},
    ),
)
class LoginView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'csrf_token': get_token(request._request)})

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            request=request._request,
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )
        if user is None:
            return Response(
                {'detail': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        login(request._request, user)
        return Response(
            _build_authenticated_session_response(user, request._request),
            status=status.HTTP_200_OK,
        )


@extend_schema_view(
    get=extend_schema(
        request=None,
        responses={200: AUTHENTICATED_SESSION_RESPONSE_SCHEMA},
    ),
)
class CurrentSessionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            _build_authenticated_session_response(
                request.user,
                request._request,
            ),
            status=status.HTTP_200_OK,
        )


@extend_schema_view(
    post=extend_schema(request=None, responses={204: None}),
)
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)
