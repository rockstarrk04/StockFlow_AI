from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Business
from accounts.permissions import IsBusinessMember

from .serializers import (
    PurchaseCreateSerializer,
    PurchaseResponseSerializer,
    SaleCreateSerializer,
    SaleResponseSerializer,
)
from .services import create_purchase, create_sale


class BusinessTransactionCreateView(APIView):
    permission_classes = [IsBusinessMember]

    input_serializer_class = None
    response_serializer_class = None

    def create_transaction(self, business, validated_data):
        raise NotImplementedError

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        input_serializer = self.input_serializer_class(
            data=request.data,
            context={'business': business},
        )
        input_serializer.is_valid(raise_exception=True)
        transaction_record = self.create_transaction(
            business,
            input_serializer.validated_data,
        )
        response_serializer = self.response_serializer_class(transaction_record)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@extend_schema_view(
    post=extend_schema(
        request=PurchaseCreateSerializer,
        responses={201: PurchaseResponseSerializer},
    ),
)
class PurchaseCreateView(BusinessTransactionCreateView):
    input_serializer_class = PurchaseCreateSerializer
    response_serializer_class = PurchaseResponseSerializer

    def create_transaction(self, business, validated_data):
        return create_purchase(
            business=business,
            supplier=validated_data.get('supplier'),
            items=validated_data['items'],
        )


@extend_schema_view(
    post=extend_schema(
        request=SaleCreateSerializer,
        responses={201: SaleResponseSerializer},
    ),
)
class SaleCreateView(BusinessTransactionCreateView):
    input_serializer_class = SaleCreateSerializer
    response_serializer_class = SaleResponseSerializer

    def create_transaction(self, business, validated_data):
        return create_sale(
            business=business,
            customer=validated_data.get('customer'),
            items=validated_data['items'],
        )
