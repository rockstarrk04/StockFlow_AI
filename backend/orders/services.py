from collections import defaultdict
from decimal import Decimal

from django.db import transaction
from rest_framework.exceptions import ValidationError

from inventory.models import Product, StockMovement

from .models import Purchase, PurchaseItem, Sale, SaleItem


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


def _lock_products(business, items):
    if not items:
        raise ValidationError({'items': 'At least one item is required.'})

    product_ids = {item['product'].pk for item in items}
    products = Product.objects.select_for_update().filter(
        business_id=business.pk,
        pk__in=product_ids,
    ).order_by('pk')
    products_by_id = {product.pk: product for product in products}

    if products_by_id.keys() != product_ids:
        raise ValidationError({
            'items': 'Every product must belong to the authorized business.'
        })
    if any(product.is_archived for product in products_by_id.values()):
        raise ValidationError({'items': 'Archived products cannot be transacted.'})
    if any(item['quantity'] <= 0 for item in items):
        raise ValidationError({'items': 'Quantities must be positive.'})

    return products_by_id


@transaction.atomic
def create_purchase(*, business, supplier, items):
    items = list(items)
    products_by_id = _lock_products(business, items)

    if supplier is not None and (
        supplier.business_id != business.pk or supplier.is_archived
    ):
        raise ValidationError({
            'supplier': 'The supplier must be active and belong to this business.'
        })

    purchase = Purchase.objects.create(
        business=business,
        supplier=supplier,
    )
    for item in items:
        product = products_by_id[item['product'].pk]
        quantity = item['quantity']
        purchase_item = PurchaseItem.objects.create(
            purchase=purchase,
            product=product,
            quantity=quantity,
            unit_cost=item['unit_cost'],
        )
        product.quantity_on_hand += quantity
        product.save(update_fields=['quantity_on_hand', 'updated_at'])
        _record_stock_movement(
            business=business,
            product=product,
            purchase_item=purchase_item,
            quantity_delta=quantity,
        )

    return purchase


@transaction.atomic
def create_sale(*, business, customer, items):
    items = list(items)
    products_by_id = _lock_products(business, items)

    if customer is not None and (
        customer.business_id != business.pk or customer.is_archived
    ):
        raise ValidationError({
            'customer': 'The customer must be active and belong to this business.'
        })

    requested_quantities = defaultdict(lambda: Decimal('0'))
    for item in items:
        requested_quantities[item['product'].pk] += item['quantity']

    for product_id, requested_quantity in requested_quantities.items():
        if products_by_id[product_id].quantity_on_hand < requested_quantity:
            raise ValidationError({
                'items': f'Insufficient stock for product {product_id}.'
            })

    sale = Sale.objects.create(
        business=business,
        customer=customer,
    )
    for item in items:
        product = products_by_id[item['product'].pk]
        quantity = item['quantity']
        sale_item = SaleItem.objects.create(
            sale=sale,
            product=product,
            quantity=quantity,
            unit_price=item['unit_price'],
        )
        product.quantity_on_hand -= quantity
        product.save(update_fields=['quantity_on_hand', 'updated_at'])
        _record_stock_movement(
            business=business,
            product=product,
            sale_item=sale_item,
            quantity_delta=-quantity,
        )

    return sale
