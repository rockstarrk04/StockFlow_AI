from django.core.exceptions import ValidationError
from django.db import models

from accounts.models import Business
from customers.models import Customer
from inventory.models import Product
from suppliers.models import Supplier


class Purchase(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name='purchases',
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='purchases',
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self):
        if (
            self.supplier_id
            and self.business_id
            and self.supplier.business_id != self.business_id
        ):
            raise ValidationError({
                'supplier': 'The supplier must belong to the same business as the purchase.'
            })

    def __str__(self):
        return f'Purchase {self.pk}'


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.PROTECT,
        related_name='items',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='purchase_items',
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='purchase_item_quantity_positive',
            ),
            models.CheckConstraint(
                condition=models.Q(unit_cost__gte=0),
                name='purchase_item_cost_nonnegative',
            ),
        ]

    def clean(self):
        if (
            self.purchase_id
            and self.product_id
            and self.purchase.business_id != self.product.business_id
        ):
            raise ValidationError({
                'product': 'The product must belong to the same business as the purchase.'
            })

    def __str__(self):
        return f'{self.product} x {self.quantity}'


class Sale(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name='sales',
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='sales',
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self):
        if (
            self.customer_id
            and self.business_id
            and self.customer.business_id != self.business_id
        ):
            raise ValidationError({
                'customer': 'The customer must belong to the same business as the sale.'
            })

    def __str__(self):
        return f'Sale {self.pk}'


class SaleItem(models.Model):
    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        related_name='items',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='sale_items',
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='sale_item_quantity_positive',
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name='sale_item_price_nonnegative',
            ),
        ]

    def clean(self):
        if (
            self.sale_id
            and self.product_id
            and self.sale.business_id != self.product.business_id
        ):
            raise ValidationError({
                'product': 'The product must belong to the same business as the sale.'
            })

    def __str__(self):
        return f'{self.product} x {self.quantity}'
