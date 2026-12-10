from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from accounts.models import Business


class Category(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name='categories',
    )
    name = models.CharField(max_length=100)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name='products',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    selling_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    quantity_on_hand = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    reorder_level = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                fields=['business', 'sku'],
                name='uniq_product_business_sku',
            ),
            models.CheckConstraint(
                condition=models.Q(quantity_on_hand__gte=0),
                name='product_quantity_nonnegative',
            ),
            models.CheckConstraint(
                condition=models.Q(reorder_level__gte=0),
                name='product_reorder_nonnegative',
            ),
        ]

    def clean(self):
        if (
            self.category_id
            and self.business_id
            and self.category.business_id != self.business_id
        ):
            raise ValidationError({
                'category': 'The category must belong to the same business as the product.'
            })

    def __str__(self):
        return f'{self.name} ({self.sku})'


class StockMovement(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name='stock_movements',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='stock_movements',
    )
    purchase_item = models.ForeignKey(
        'orders.PurchaseItem',
        on_delete=models.PROTECT,
        related_name='stock_movements',
        null=True,
        blank=True,
    )
    sale_item = models.ForeignKey(
        'orders.SaleItem',
        on_delete=models.PROTECT,
        related_name='stock_movements',
        null=True,
        blank=True,
    )
    quantity_delta = models.DecimalField(max_digits=14, decimal_places=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        purchase_item__isnull=False,
                        sale_item__isnull=True,
                        quantity_delta__gt=0,
                    )
                    | models.Q(
                        purchase_item__isnull=True,
                        sale_item__isnull=False,
                        quantity_delta__lt=0,
                    )
                ),
                name='stock_movement_source_sign',
            ),
        ]

    def clean(self):
        if self.business_id and self.product_id:
            if self.product.business_id != self.business_id:
                raise ValidationError({
                    'product': 'The product must belong to the same business as the movement.'
                })

        if self.purchase_item_id:
            if (
                self.purchase_item.product_id != self.product_id
                or self.purchase_item.purchase.business_id != self.business_id
            ):
                raise ValidationError({
                    'purchase_item': 'The purchase item must match the movement business and product.'
                })

        if self.sale_item_id:
            if (
                self.sale_item.product_id != self.product_id
                or self.sale_item.sale.business_id != self.business_id
            ):
                raise ValidationError({
                    'sale_item': 'The sale item must match the movement business and product.'
                })

    def __str__(self):
        return f'{self.product}: {self.quantity_delta}'
