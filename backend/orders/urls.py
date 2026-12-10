from rest_framework.routers import DefaultRouter

from .views import PurchaseViewSet, SaleViewSet

router = DefaultRouter()
router.register('purchases', PurchaseViewSet, basename='business-purchase')
router.register('sales', SaleViewSet, basename='business-sale')

urlpatterns = router.urls
