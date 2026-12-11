from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import filters, mixins, viewsets

from accounts.models import Business
from accounts.permissions import IsBusinessMember
from inventory.views import InventoryPagination

from .models import Purchase, Sale
from .serializers import (
    PurchaseCreateSerializer,
    PurchaseReadSerializer,
    SaleCreateSerializer,
    SaleReadSerializer,
)


class BusinessScopedOrderViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [IsBusinessMember]
    pagination_class = InventoryPagination
    filter_backends = [filters.SearchFilter]
    read_serializer_class = None
    create_serializer_class = None

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(business_id=self.kwargs['business_id'])
            .order_by('-created_at', '-id')
            .distinct()
        )

    def get_serializer_class(self):
        if self.action in {'list', 'retrieve'}:
            return self.read_serializer_class
        return self.create_serializer_class

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['business'] = get_object_or_404(
            Business,
            pk=self.kwargs['business_id'],
        )
        return context


@extend_schema_view(
    list=extend_schema(responses={200: PurchaseReadSerializer(many=True)}),
    retrieve=extend_schema(responses={200: PurchaseReadSerializer}),
    create=extend_schema(
        request=PurchaseCreateSerializer,
        responses={201: PurchaseCreateSerializer},
    ),
)
class PurchaseViewSet(BusinessScopedOrderViewSet):
    queryset = Purchase.objects.select_related('supplier').prefetch_related(
        'items__product',
    )
    read_serializer_class = PurchaseReadSerializer
    create_serializer_class = PurchaseCreateSerializer
    search_fields = ['supplier__name', 'items__product__name', 'items__product__sku']


@extend_schema_view(
    list=extend_schema(responses={200: SaleReadSerializer(many=True)}),
    retrieve=extend_schema(responses={200: SaleReadSerializer}),
    create=extend_schema(
        request=SaleCreateSerializer,
        responses={201: SaleCreateSerializer},
    ),
)
class SaleViewSet(BusinessScopedOrderViewSet):
    queryset = Sale.objects.select_related('customer').prefetch_related(
        'items__product',
    )
    read_serializer_class = SaleReadSerializer
    create_serializer_class = SaleCreateSerializer
    search_fields = ['customer__name', 'items__product__name', 'items__product__sku']
