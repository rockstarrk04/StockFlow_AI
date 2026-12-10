from collections import defaultdict
from decimal import Decimal

from django.db import transaction
from rest_framework.exceptions import ValidationError

from inventory.models import Product, StockMovement

from .models import Purchase, PurchaseItem, Sale, SaleItem


def _lock_products(business, items):
    product_ids = sorted({item['product'].pk for item in items})
    products = Product.objects.filter(
        business_id=business.pk,
        pk__in=product_ids,
    ).order_by('pk').select_for_update()
    locked_products = {product.pk: product for product in products}

    if len(locked_products) != len(product_ids):
        raise ValidationError({
            'items': 'One or more products do not belong to this business.'
        })

    return locked_products


def _record_stock_movement(
    *,
    business,
    product,
    quantity_delta,
    purchase_item=None,
    sale_item=None,
):
    return StockMovement.objects.create(
        business=business,
        product=product,
        purchase_item=purchase_item,
        sale_item=sale_item,
        quantity_delta=quantity_delta,
    )


def _update_product_quantity(product, quantity_delta):
    product.quantity_on_hand += quantity_delta
    product.save(update_fields=['quantity_on_hand', 'updated_at'])


@transaction.atomic
def create_purchase(*, business, supplier, items):
    if not items:
        raise ValidationError({'items': 'At least one item is required.'})
    if supplier is not None and supplier.business_id != business.pk:
        raise ValidationError({
            'supplier': 'The supplier must belong to this business.'
        })

    products = _lock_products(business, items)
    purchase = Purchase.objects.create(business=business, supplier=supplier)

    for item_data in items:
        product = products[item_data['product'].pk]
        quantity = item_data['quantity']
        purchase_item = PurchaseItem.objects.create(
            purchase=purchase,
            product=product,
            quantity=quantity,
            unit_cost=item_data['unit_cost'],
        )
        _record_stock_movement(
            business=business,
            product=product,
            purchase_item=purchase_item,
            quantity_delta=quantity,
        )
        _update_product_quantity(product, quantity)

    return purchase


@transaction.atomic
def create_sale(*, business, customer, items):
    if not items:
        raise ValidationError({'items': 'At least one item is required.'})
    if customer is not None and customer.business_id != business.pk:
        raise ValidationError({
            'customer': 'The customer must belong to this business.'
        })

    products = _lock_products(business, items)
    requested_quantities = defaultdict(lambda: Decimal('0'))
    for item_data in items:
        requested_quantities[item_data['product'].pk] += item_data['quantity']

    for product_id, requested_quantity in requested_quantities.items():
        if products[product_id].quantity_on_hand < requested_quantity:
            raise ValidationError({
                'items': (
                    f'Insufficient stock for product {product_id}; '
                    'available quantity is too low.'
                )
            })

    sale = Sale.objects.create(business=business, customer=customer)

    for item_data in items:
        product = products[item_data['product'].pk]
        quantity = item_data['quantity']
        sale_item = SaleItem.objects.create(
            sale=sale,
            product=product,
            quantity=quantity,
            unit_price=item_data['unit_price'],
        )
        _record_stock_movement(
            business=business,
            product=product,
            sale_item=sale_item,
            quantity_delta=-quantity,
        )
        _update_product_quantity(product, -quantity)

    return sale
