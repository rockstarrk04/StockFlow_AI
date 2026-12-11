from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsBusinessAdmin

from .forecasting import (
    DEFAULT_FORECAST_DAYS,
    DEFAULT_LOOKBACK_DAYS,
    get_demand_forecast,
    parse_positive_int_param,
)
from .serializers import (
    DashboardAnalyticsSerializer,
    DemandForecastSerializer,
    InventoryReportSerializer,
    SalesReportSerializer,
)
from .services import (
    build_csv_response,
    get_dashboard_summary,
    get_inventory_report,
    get_sales_report,
    parse_bool_param,
    parse_date_range,
)

DATE_RANGE_PARAMETERS = [
    OpenApiParameter(
        name='start_date',
        type=OpenApiTypes.DATE,
        location=OpenApiParameter.QUERY,
        required=False,
    ),
    OpenApiParameter(
        name='end_date',
        type=OpenApiTypes.DATE,
        location=OpenApiParameter.QUERY,
        required=False,
    ),
]

LOW_STOCK_ONLY_PARAMETER = OpenApiParameter(
    name='low_stock_only',
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    required=False,
)


class DashboardAnalyticsView(APIView):
    permission_classes = [IsBusinessAdmin]

    @extend_schema(
        parameters=DATE_RANGE_PARAMETERS,
        responses={200: DashboardAnalyticsSerializer},
    )
    def get(self, request, business_id):
        start_date, end_date = parse_date_range(request.query_params)
        data = get_dashboard_summary(
            business_id,
            start_date=start_date,
            end_date=end_date,
        )
        return Response(data)


class InventoryReportView(APIView):
    permission_classes = [IsBusinessAdmin]

    @extend_schema(
        parameters=[LOW_STOCK_ONLY_PARAMETER],
        responses={200: InventoryReportSerializer},
    )
    def get(self, request, business_id):
        low_stock_only = parse_bool_param(request.query_params, 'low_stock_only')
        return Response(
            get_inventory_report(business_id, low_stock_only=low_stock_only),
        )


class InventoryReportExportView(APIView):
    permission_classes = [IsBusinessAdmin]

    @extend_schema(
        parameters=[LOW_STOCK_ONLY_PARAMETER],
        responses={200: OpenApiTypes.BINARY},
    )
    def get(self, request, business_id):
        low_stock_only = parse_bool_param(request.query_params, 'low_stock_only')
        report = get_inventory_report(business_id, low_stock_only=low_stock_only)
        headers = [
            'Product ID',
            'Name',
            'SKU',
            'Category',
            'Quantity On Hand',
            'Reorder Level',
            'Cost Price',
            'Selling Price',
            'Stock Value (Cost)',
            'Retail Value',
            'Low Stock',
        ]
        rows = [
            [
                row['id'],
                row['name'],
                row['sku'],
                row['category_name'],
                row['quantity_on_hand'],
                row['reorder_level'],
                row['cost_price'],
                row['selling_price'],
                row['stock_value'],
                row['retail_value'],
                'Yes' if row['is_low_stock'] else 'No',
            ]
            for row in report['rows']
        ]
        return build_csv_response(
            f'business-{business_id}-inventory-report.csv',
            headers,
            rows,
        )


class SalesReportView(APIView):
    permission_classes = [IsBusinessAdmin]

    @extend_schema(
        parameters=DATE_RANGE_PARAMETERS,
        responses={200: SalesReportSerializer},
    )
    def get(self, request, business_id):
        start_date, end_date = parse_date_range(request.query_params)
        return Response(
            get_sales_report(
                business_id,
                start_date=start_date,
                end_date=end_date,
            ),
        )


class SalesReportExportView(APIView):
    permission_classes = [IsBusinessAdmin]

    @extend_schema(
        parameters=DATE_RANGE_PARAMETERS,
        responses={200: OpenApiTypes.BINARY},
    )
    def get(self, request, business_id):
        start_date, end_date = parse_date_range(request.query_params)
        report = get_sales_report(
            business_id,
            start_date=start_date,
            end_date=end_date,
        )
        headers = [
            'Sale ID',
            'Recorded At',
            'Customer',
            'Item Count',
            'Total Amount',
        ]
        rows = [
            [
                row['id'],
                row['created_at'].isoformat(),
                row['customer_name'],
                row['item_count'],
                row['total_amount'],
            ]
            for row in report['sales']
        ]
        return build_csv_response(
            f'business-{business_id}-sales-report.csv',
            headers,
            rows,
        )


class DemandForecastView(APIView):
    permission_classes = [IsBusinessAdmin]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='lookback_days',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
            ),
            OpenApiParameter(
                name='forecast_days',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
            ),
        ],
        responses={200: DemandForecastSerializer},
    )
    def get(self, request, business_id):
        lookback_days = parse_positive_int_param(
            request.query_params,
            'lookback_days',
            DEFAULT_LOOKBACK_DAYS,
            min_value=1,
            max_value=365,
        )
        forecast_days = parse_positive_int_param(
            request.query_params,
            'forecast_days',
            DEFAULT_FORECAST_DAYS,
            min_value=1,
            max_value=90,
        )
        return Response(
            get_demand_forecast(
                business_id,
                lookback_days=lookback_days,
                forecast_days=forecast_days,
            ),
        )
