from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets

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


class PurchaseViewSet(BusinessScopedOrderCreateViewSet):
    serializer_class = PurchaseCreateSerializer


class SaleViewSet(BusinessScopedOrderCreateViewSet):
    serializer_class = SaleCreateSerializer
