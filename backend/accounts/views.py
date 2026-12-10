from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import LoginSerializer, RegistrationSerializer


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
        memberships = user.business_memberships.select_related('business').order_by(
            'business_id'
        )
        return Response(
            {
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
                'csrf_token': get_token(request._request),
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)
