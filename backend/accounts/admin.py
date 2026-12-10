from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Business, BusinessMembership, User


class AllFieldsAdmin(admin.ModelAdmin):
    def get_list_display(self, request):
        return [field.name for field in self.model._meta.fields]


admin.site.register([Business, BusinessMembership], AllFieldsAdmin)
admin.site.register(User, UserAdmin)
