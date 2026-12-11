"""
URL configuration for backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path(
        'api/docs/',
        SpectacularSwaggerView.as_view(url_name='schema'),
        name='swagger-ui',
    ),
    path('api/accounts/', include('accounts.urls')),
    path(
        'api/businesses/<int:business_id>/',
        include('inventory.urls'),
    ),
    path(
        'api/businesses/<int:business_id>/',
        include('suppliers.urls'),
    ),
    path(
        'api/businesses/<int:business_id>/',
        include('customers.urls'),
    ),
    path(
        'api/businesses/<int:business_id>/',
        include('orders.urls'),
    ),
    path(
        'api/businesses/<int:business_id>/',
        include('analytics.urls'),
    ),
    path(
        'api/businesses/<int:business_id>/',
        include('ai_assistant.urls'),
    ),
    path('admin/', admin.site.urls),
]
