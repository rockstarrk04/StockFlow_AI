from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from drf_spectacular.utils import extend_schema, extend_schema_view

from accounts.models import Business
from accounts.permissions import IsBusinessMember

from .serializers import PurchaseCreateSerializer, SaleCreateSerializer


class BusinessScopedOrderCreateViewSet(
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [IsBusinessMember]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['business'] = get_object_or_404(
            Business,
            pk=self.kwargs['business_id'],
        )
        return context


@extend_schema_view(
    create=extend_schema(
        request=PurchaseCreateSerializer,
        responses={201: PurchaseCreateSerializer},
    ),
)
class PurchaseViewSet(BusinessScopedOrderCreateViewSet):
    serializer_class = PurchaseCreateSerializer


@extend_schema_view(
    create=extend_schema(
        request=SaleCreateSerializer,
        responses={201: SaleCreateSerializer},
    ),
)
class SaleViewSet(BusinessScopedOrderCreateViewSet):
    serializer_class = SaleCreateSerializer
