from django.urls import path

from .views import (
    DashboardAnalyticsView,
    DemandForecastView,
    InventoryReportExportView,
    InventoryReportView,
    SalesReportExportView,
    SalesReportView,
)

urlpatterns = [
    path(
        'analytics/dashboard/',
        DashboardAnalyticsView.as_view(),
        name='business-analytics-dashboard',
    ),
    path(
        'analytics/inventory-report/',
        InventoryReportView.as_view(),
        name='business-inventory-report',
    ),
    path(
        'analytics/inventory-report/export/',
        InventoryReportExportView.as_view(),
        name='business-inventory-report-export',
    ),
    path(
        'analytics/sales-report/',
        SalesReportView.as_view(),
        name='business-sales-report',
    ),
    path(
        'analytics/sales-report/export/',
        SalesReportExportView.as_view(),
        name='business-sales-report-export',
    ),
    path(
        'analytics/forecast/',
        DemandForecastView.as_view(),
        name='business-analytics-forecast',
    ),
]
