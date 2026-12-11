from collections.abc import Mapping
from decimal import Decimal

from rest_framework import serializers

from .models import Category, Product


class BusinessScopedModelSerializer(serializers.ModelSerializer):
    business = serializers.PrimaryKeyRelatedField(read_only=True)

    def get_business_context(self):
        business = self.context.get('business')
        if business is None:
            raise serializers.ValidationError({
                'business': 'The authorized business must be provided in serializer context.'
            })
        return business

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            writable_fields = {
                name for name, field in self.fields.items() if not field.read_only
            }
            unexpected_fields = set(data) - writable_fields
            if unexpected_fields:
                raise serializers.ValidationError({
                    field: ['This field is not allowed.']
                    for field in sorted(unexpected_fields)
                })
        return super().to_internal_value(data)

    def validate(self, attrs):
        business = self.get_business_context()
        if self.instance is not None and self.instance.business_id != business.pk:
            raise serializers.ValidationError({
                'business': 'The object must belong to the authorized business.'
            })
        return attrs

    def create(self, validated_data):
        validated_data['business'] = self.get_business_context()
        return super().create(validated_data)


class CategorySerializer(BusinessScopedModelSerializer):
    class Meta:
        model = Category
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


class ProductSerializer(BusinessScopedModelSerializer):
    cost_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.00'),
        required=False,
    )
    selling_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.00'),
        required=False,
    )
    reorder_level = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        min_value=Decimal('0.000'),
        required=False,
    )

    class Meta:
        model = Product
        fields = (
            'id',
            'business',
            'category',
            'name',
            'sku',
            'description',
            'cost_price',
            'selling_price',
            'quantity_on_hand',
            'reorder_level',
            'is_archived',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'business',
            'quantity_on_hand',
            'is_archived',
            'created_at',
            'updated_at',
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        business = self.get_business_context()
        category = attrs.get(
            'category',
            self.instance.category if self.instance is not None else None,
        )
        if category is not None and category.business_id != business.pk:
            raise serializers.ValidationError({
                'category': 'The category must belong to the authorized business.'
            })
        if (
            'category' in attrs
            and category is not None
            and category.is_archived
            and (
                self.instance is None
                or self.instance.category_id != category.pk
            )
        ):
            raise serializers.ValidationError({
                'category': 'The category must be active.'
            })

        sku = attrs.get('sku', self.instance.sku if self.instance is not None else None)
        if sku is not None:
            duplicate_sku_qs = Product.objects.filter(business=business, sku=sku)
            if self.instance is not None:
                duplicate_sku_qs = duplicate_sku_qs.exclude(pk=self.instance.pk)
            if duplicate_sku_qs.exists():
                raise serializers.ValidationError({
                    'sku': 'A product with this SKU already exists in this business.'
                })
        return attrs
