from rest_framework.routers import DefaultRouter

from .views import CustomerViewSet

router = DefaultRouter()
router.register('customers', CustomerViewSet, basename='business-customer')

urlpatterns = router.urls
