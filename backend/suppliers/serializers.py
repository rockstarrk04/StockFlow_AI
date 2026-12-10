from inventory.serializers import BusinessScopedModelSerializer

from .models import Supplier


class SupplierSerializer(BusinessScopedModelSerializer):
    class Meta:
        model = Supplier
        fields = (
            'id',
            'business',
            'name',
            'is_archived',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'business',
            'is_archived',
            'created_at',
            'updated_at',
        )
