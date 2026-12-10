from django.urls import path

from .views import PurchaseCreateView, SaleCreateView

urlpatterns = [
    path('purchases/', PurchaseCreateView.as_view(), name='business-purchase-list'),
    path('sales/', SaleCreateView.as_view(), name='business-sale-list'),
]
