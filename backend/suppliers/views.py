from rest_framework import filters

from inventory.views import BusinessScopedModelViewSet

from .models import Supplier
from .serializers import SupplierSerializer


class SupplierViewSet(BusinessScopedModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']
