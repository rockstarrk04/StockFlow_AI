from collections.abc import Mapping
from decimal import Decimal

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from customers.models import Customer
from inventory.serializers import BusinessScopedModelSerializer
from suppliers.models import Supplier

from .models import Purchase, PurchaseItem, Sale, SaleItem
from .services import create_purchase, create_sale


def _format_money(amount):
    return f'{amount.quantize(Decimal("0.01"))}'


class TransactionReadTotalsMixin:
    price_field = ''

    @extend_schema_field(serializers.IntegerField())
    def get_item_count(self, obj):
        return len(obj.items.all())

    @extend_schema_field(serializers.DecimalField(max_digits=14, decimal_places=2))
    def get_total_amount(self, obj):
        total = sum(
            (
                item.quantity * getattr(item, self.price_field)
                for item in obj.items.all()
            ),
            Decimal('0.00'),
        )
        return _format_money(total)


class PurchaseItemReadSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseItem
        fields = (
            'id',
            'product',
            'product_name',
            'product_sku',
            'quantity',
            'unit_cost',
            'line_total',
        )

    @extend_schema_field(serializers.DecimalField(max_digits=14, decimal_places=2))
    def get_line_total(self, obj):
        return _format_money(obj.quantity * obj.unit_cost)


class SaleItemReadSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = SaleItem
        fields = (
            'id',
            'product',
            'product_name',
            'product_sku',
            'quantity',
            'unit_price',
            'line_total',
        )

    @extend_schema_field(serializers.DecimalField(max_digits=14, decimal_places=2))
    def get_line_total(self, obj):
        return _format_money(obj.quantity * obj.unit_price)


class PurchaseReadSerializer(TransactionReadTotalsMixin, serializers.ModelSerializer):
    price_field = 'unit_cost'
    supplier_name = serializers.CharField(
        source='supplier.name',
        read_only=True,
        allow_null=True,
        default=None,
    )
    items = PurchaseItemReadSerializer(many=True, read_only=True)
    item_count = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Purchase
        fields = (
            'id',
            'business',
            'supplier',
            'supplier_name',
            'created_at',
            'item_count',
            'total_amount',
            'items',
        )


class SaleReadSerializer(TransactionReadTotalsMixin, serializers.ModelSerializer):
    price_field = 'unit_price'
    customer_name = serializers.CharField(
        source='customer.name',
        read_only=True,
        allow_null=True,
        default=None,
    )
    items = SaleItemReadSerializer(many=True, read_only=True)
    item_count = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Sale
        fields = (
            'id',
            'business',
            'customer',
            'customer_name',
            'created_at',
            'item_count',
            'total_amount',
            'items',
        )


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
