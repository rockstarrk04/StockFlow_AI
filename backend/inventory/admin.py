from django.contrib import admin

from .models import Category, Product, StockMovement


class AllFieldsAdmin(admin.ModelAdmin):
    def get_list_display(self, request):
        return [field.name for field in self.model._meta.fields]


admin.site.register([Category, Product, StockMovement], AllFieldsAdmin)
