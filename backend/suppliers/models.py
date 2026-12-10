from django.db import models

from accounts.models import Business


class Supplier(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name='suppliers',
    )
    name = models.CharField(max_length=255)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
