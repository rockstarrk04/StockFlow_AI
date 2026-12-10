from inventory.serializers import BusinessScopedModelSerializer

from .models import Customer


class CustomerSerializer(BusinessScopedModelSerializer):
    class Meta:
        model = Customer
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
