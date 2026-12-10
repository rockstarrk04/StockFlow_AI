from django.shortcuts import get_object_or_404
from rest_framework import filters, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from accounts.models import Business
from accounts.permissions import IsBusinessAdmin, IsBusinessMember

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


class InventoryPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class BusinessScopedModelViewSet(viewsets.ModelViewSet):
    permission_classes = [IsBusinessMember]
    pagination_class = InventoryPagination

    def get_permissions(self):
        permission_classes = (
            [IsBusinessAdmin]
            if self.action == 'destroy'
            else self.permission_classes
        )
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        queryset = super().get_queryset().filter(
            business_id=self.kwargs['business_id'],
        )
        archived_filter = self.request.query_params.get('is_archived')
        if archived_filter is None:
            return queryset.filter(is_archived=False)

        normalized_filter = archived_filter.lower()
        if normalized_filter not in {'true', 'false'}:
            raise ValidationError({
                'is_archived': 'Expected "true" or "false".'
            })
        return queryset.filter(is_archived=normalized_filter == 'true')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['business'] = get_object_or_404(
            Business,
            pk=self.kwargs['business_id'],
        )
        return context

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_archived = True
        instance.save(update_fields=['is_archived', 'updated_at'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoryViewSet(BusinessScopedModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']


class ProductViewSet(BusinessScopedModelViewSet):
    queryset = Product.objects.select_related('category').all()
    serializer_class = ProductSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'sku', 'description', 'category__name']

    def get_queryset(self):
        queryset = super().get_queryset()
        category_id = self.request.query_params.get('category')
        if category_id is None:
            return queryset

        try:
            category_id = int(category_id)
        except ValueError as error:
            raise ValidationError({
                'category': 'Must be a valid category ID.'
            }) from error

        if category_id < 1:
            raise ValidationError({
                'category': 'Must be a positive category ID.'
            })
        return queryset.filter(category_id=category_id)
