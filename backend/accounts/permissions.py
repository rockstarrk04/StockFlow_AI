from rest_framework.permissions import BasePermission

from .models import BusinessMembership


class IsBusinessMember(BasePermission):
    allowed_roles = (
        BusinessMembership.Role.ADMIN,
        BusinessMembership.Role.STAFF,
    )
    message = 'You do not have access to this business.'

    def has_permission(self, request, view):
        business_id = getattr(view, 'kwargs', {}).get('business_id')
        if not request.user.is_authenticated or business_id is None:
            return False

        return BusinessMembership.objects.filter(
            business_id=business_id,
            user=request.user,
            role__in=self.allowed_roles,
        ).exists()


class IsBusinessAdmin(IsBusinessMember):
    allowed_roles = (BusinessMembership.Role.ADMIN,)
    message = 'Admin membership is required for this action.'
