from rest_framework import serializers


class TopSellingProductSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    name = serializers.CharField()
    sku = serializers.CharField()
    units_sold = serializers.DecimalField(max_digits=14, decimal_places=3)
    revenue = serializers.DecimalField(max_digits=14, decimal_places=2)


class SalesByDateSerializer(serializers.Serializer):
    date = serializers.DateField()
    revenue = serializers.DecimalField(max_digits=14, decimal_places=2)
    sales_count = serializers.IntegerField()


class StockByCategorySerializer(serializers.Serializer):
    category_id = serializers.IntegerField(allow_null=True)
    category_name = serializers.CharField()
    product_count = serializers.IntegerField()
    stock_value = serializers.DecimalField(max_digits=16, decimal_places=2)


class LowStockProductSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    sku = serializers.CharField()
    category_name = serializers.CharField()
    quantity_on_hand = serializers.DecimalField(max_digits=14, decimal_places=3)
    reorder_level = serializers.DecimalField(max_digits=14, decimal_places=3)


class DashboardAnalyticsSerializer(serializers.Serializer):
    start_date = serializers.DateField(allow_null=True)
    end_date = serializers.DateField(allow_null=True)
    total_products = serializers.IntegerField()
    total_stock_value = serializers.DecimalField(max_digits=16, decimal_places=2)
    low_stock_count = serializers.IntegerField()
    total_sales_revenue = serializers.DecimalField(max_digits=16, decimal_places=2)
    total_sales_count = serializers.IntegerField()
    total_units_sold = serializers.DecimalField(max_digits=16, decimal_places=3)
    top_selling_products = TopSellingProductSerializer(many=True)
    sales_by_date = SalesByDateSerializer(many=True)
    stock_by_category = StockByCategorySerializer(many=True)
    low_stock_products = LowStockProductSerializer(many=True)


class InventoryReportRowSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    sku = serializers.CharField()
    category_name = serializers.CharField()
    quantity_on_hand = serializers.DecimalField(max_digits=14, decimal_places=3)
    reorder_level = serializers.DecimalField(max_digits=14, decimal_places=3)
    cost_price = serializers.DecimalField(max_digits=12, decimal_places=2)
    selling_price = serializers.DecimalField(max_digits=12, decimal_places=2)
    stock_value = serializers.DecimalField(max_digits=16, decimal_places=2)
    retail_value = serializers.DecimalField(max_digits=16, decimal_places=2)
    is_low_stock = serializers.BooleanField()


class InventoryReportSerializer(serializers.Serializer):
    low_stock_only = serializers.BooleanField()
    total_products = serializers.IntegerField()
    low_stock_count = serializers.IntegerField()
    total_stock_value = serializers.DecimalField(max_digits=16, decimal_places=2)
    total_retail_value = serializers.DecimalField(max_digits=16, decimal_places=2)
    rows = InventoryReportRowSerializer(many=True)


class SalesReportOrderRowSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    created_at = serializers.DateTimeField()
    customer_name = serializers.CharField()
    item_count = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=14, decimal_places=2)


class SalesReportSerializer(serializers.Serializer):
    start_date = serializers.DateField(allow_null=True)
    end_date = serializers.DateField(allow_null=True)
    total_sales_count = serializers.IntegerField()
    total_units_sold = serializers.DecimalField(max_digits=16, decimal_places=3)
    total_revenue = serializers.DecimalField(max_digits=16, decimal_places=2)
    product_breakdown = TopSellingProductSerializer(many=True)
    sales = SalesReportOrderRowSerializer(many=True)


class DemandForecastItemSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    name = serializers.CharField()
    sku = serializers.CharField()
    category_name = serializers.CharField()
    current_stock = serializers.DecimalField(max_digits=14, decimal_places=3)
    reorder_level = serializers.DecimalField(max_digits=14, decimal_places=3)
    sold_in_window = serializers.DecimalField(max_digits=16, decimal_places=3)
    avg_daily_demand = serializers.DecimalField(max_digits=14, decimal_places=3)
    estimated_demand = serializers.DecimalField(max_digits=14, decimal_places=3)
    projected_shortfall = serializers.DecimalField(max_digits=14, decimal_places=3)
    days_of_stock_left = serializers.DecimalField(
        max_digits=12,
        decimal_places=1,
        allow_null=True,
    )
    stockout_risk = serializers.ChoiceField(choices=['high', 'medium', 'low'])
    recommended_reorder_qty = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
    )


class DemandForecastSerializer(serializers.Serializer):
    advisory_only = serializers.BooleanField()
    method = serializers.CharField()
    lookback_days = serializers.IntegerField()
    forecast_days = serializers.IntegerField()
    window_start = serializers.DateField()
    window_end = serializers.DateField()
    total_products = serializers.IntegerField()
    high_risk_count = serializers.IntegerField()
    at_risk_count = serializers.IntegerField()
    products_needing_reorder = serializers.IntegerField()
    total_estimated_demand = serializers.DecimalField(
        max_digits=16,
        decimal_places=3,
    )
    total_recommended_reorder_qty = serializers.DecimalField(
        max_digits=16,
        decimal_places=3,
    )
    items = DemandForecastItemSerializer(many=True)
