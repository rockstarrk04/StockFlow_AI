from rest_framework import filters

from inventory.views import BusinessScopedModelViewSet

from .models import Customer
from .serializers import CustomerSerializer


class CustomerViewSet(BusinessScopedModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']
