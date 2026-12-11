from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.models import BusinessMembership
from accounts.permissions import IsBusinessMember

from .serializers import (
    AssistantChatRequestSerializer,
    AssistantChatResponseSerializer,
)
from .services import ask_business_assistant


class AssistantChatView(APIView):
    permission_classes = [IsBusinessMember]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'ai_assistant'

    @extend_schema(
        request=AssistantChatRequestSerializer,
        responses={200: AssistantChatResponseSerializer},
    )
    def post(self, request, business_id):
        serializer = AssistantChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        membership = get_object_or_404(
            BusinessMembership.objects.select_related('business'),
            business_id=business_id,
            user=request.user,
        )

        result = ask_business_assistant(
            business=membership.business,
            role=membership.role,
            question=serializer.validated_data['question'],
            mode=serializer.validated_data['mode'],
            lookback_days=serializer.validated_data['lookback_days'],
            forecast_days=serializer.validated_data['forecast_days'],
        )
        return Response(result, status=status.HTTP_200_OK)
