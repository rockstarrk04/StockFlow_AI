from collections.abc import Mapping
from decimal import Decimal

from rest_framework import serializers

from customers.models import Customer
from inventory.models import Product
from suppliers.models import Supplier

from .models import Purchase, PurchaseItem, Sale, SaleItem


class StrictInputSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unexpected_fields = set(data) - set(self.fields)
            if unexpected_fields:
                raise serializers.ValidationError({
                    field: ['This field is not allowed.']
                    for field in sorted(unexpected_fields)
                })
        return super().to_internal_value(data)


class PurchaseItemInputSerializer(StrictInputSerializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    quantity = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        min_value=Decimal('0.001'),
    )
    unit_cost = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.00'),
    )

    def validate_product(self, product):
        business = self.context.get('business')
        if business is None or product.business_id != business.pk:
            raise serializers.ValidationError(
                'The product must belong to the authorized business.'
            )
        return product


class SaleItemInputSerializer(StrictInputSerializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    quantity = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        min_value=Decimal('0.001'),
    )
    unit_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.00'),
    )

    def validate_product(self, product):
        business = self.context.get('business')
        if business is None or product.business_id != business.pk:
            raise serializers.ValidationError(
                'The product must belong to the authorized business.'
            )
        return product


class PurchaseCreateSerializer(StrictInputSerializer):
    supplier = serializers.PrimaryKeyRelatedField(
        queryset=Supplier.objects.all(),
        required=False,
        allow_null=True,
    )
    items = PurchaseItemInputSerializer(many=True, allow_empty=False)

    def validate_supplier(self, supplier):
        business = self.context.get('business')
        if business is None or supplier.business_id != business.pk:
            raise serializers.ValidationError(
                'The supplier must belong to the authorized business.'
            )
        return supplier


class SaleCreateSerializer(StrictInputSerializer):
    customer = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.all(),
        required=False,
        allow_null=True,
    )
    items = SaleItemInputSerializer(many=True, allow_empty=False)

    def validate_customer(self, customer):
        business = self.context.get('business')
        if business is None or customer.business_id != business.pk:
            raise serializers.ValidationError(
                'The customer must belong to the authorized business.'
            )
        return customer


class PurchaseItemResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseItem
        fields = ('id', 'product', 'quantity', 'unit_cost')
        read_only_fields = fields


class SaleItemResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaleItem
        fields = ('id', 'product', 'quantity', 'unit_price')
        read_only_fields = fields


class PurchaseResponseSerializer(serializers.ModelSerializer):
    items = PurchaseItemResponseSerializer(many=True, read_only=True)

    class Meta:
        model = Purchase
        fields = ('id', 'business', 'supplier', 'created_at', 'items')
        read_only_fields = fields


class SaleResponseSerializer(serializers.ModelSerializer):
    items = SaleItemResponseSerializer(many=True, read_only=True)

    class Meta:
        model = Sale
        fields = ('id', 'business', 'customer', 'created_at', 'items')
        read_only_fields = fields
