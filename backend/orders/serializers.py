from collections.abc import Mapping
from decimal import Decimal

from rest_framework import serializers

from customers.models import Customer
from inventory.models import Product
from inventory.serializers import BusinessScopedModelSerializer
from suppliers.models import Supplier

from .models import Purchase, PurchaseItem, Sale, SaleItem
from .services import create_purchase, create_sale


class TransactionItemSerializer(serializers.ModelSerializer):
    quantity = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        min_value=Decimal('0.001'),
    )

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


class PurchaseItemSerializer(TransactionItemSerializer):
    unit_cost = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.00'),
    )

    class Meta:
        model = PurchaseItem
        fields = ('id', 'product', 'quantity', 'unit_cost')
        read_only_fields = ('id',)


class SaleItemSerializer(TransactionItemSerializer):
    unit_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.00'),
    )

    class Meta:
        model = SaleItem
        fields = ('id', 'product', 'quantity', 'unit_price')
        read_only_fields = ('id',)


class PurchaseCreateSerializer(BusinessScopedModelSerializer):
    supplier = serializers.PrimaryKeyRelatedField(
        queryset=Supplier.objects.all(),
        required=False,
        allow_null=True,
    )
    items = PurchaseItemSerializer(many=True, allow_empty=False)

    class Meta:
        model = Purchase
        fields = ('id', 'business', 'supplier', 'created_at', 'items')
        read_only_fields = ('id', 'business', 'created_at')

    def validate(self, attrs):
        attrs = super().validate(attrs)
        business = self.get_business_context()
        supplier = attrs.get('supplier')
        if supplier is not None and (
            supplier.business_id != business.pk or supplier.is_archived
        ):
            raise serializers.ValidationError({
                'supplier': 'The supplier must be active and belong to this business.'
            })

        for item in attrs['items']:
            product = item['product']
            if product.business_id != business.pk or product.is_archived:
                raise serializers.ValidationError({
                    'items': 'Each product must be active and belong to this business.'
                })
        return attrs

    def create(self, validated_data):
        items = validated_data.pop('items')
        return create_purchase(
            business=self.get_business_context(),
            supplier=validated_data.get('supplier'),
            items=items,
        )


class SaleCreateSerializer(BusinessScopedModelSerializer):
    customer = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.all(),
        required=False,
        allow_null=True,
    )
    items = SaleItemSerializer(many=True, allow_empty=False)

    class Meta:
        model = Sale
        fields = ('id', 'business', 'customer', 'created_at', 'items')
        read_only_fields = ('id', 'business', 'created_at')

    def validate(self, attrs):
        attrs = super().validate(attrs)
        business = self.get_business_context()
        customer = attrs.get('customer')
        if customer is not None and (
            customer.business_id != business.pk or customer.is_archived
        ):
            raise serializers.ValidationError({
                'customer': 'The customer must be active and belong to this business.'
            })

        for item in attrs['items']:
            product = item['product']
            if product.business_id != business.pk or product.is_archived:
                raise serializers.ValidationError({
                    'items': 'Each product must be active and belong to this business.'
                })
        return attrs

    def create(self, validated_data):
        items = validated_data.pop('items')
        return create_sale(
            business=self.get_business_context(),
            customer=validated_data.get('customer'),
            items=items,
        )
