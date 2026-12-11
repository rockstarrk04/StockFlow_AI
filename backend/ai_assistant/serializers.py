from collections.abc import Mapping

from rest_framework import serializers


class AssistantChatRequestSerializer(serializers.Serializer):
    MODE_CHOICES = (
        ('general', 'General'),
        ('sales_summary', 'Sales summary'),
        ('low_stock', 'Low stock'),
        ('forecast_explain', 'Forecast explanation'),
    )

    question = serializers.CharField(max_length=1000)
    mode = serializers.ChoiceField(
        choices=MODE_CHOICES,
        default='general',
        required=False,
    )
    lookback_days = serializers.IntegerField(
        min_value=1,
        max_value=365,
        default=30,
        required=False,
    )
    forecast_days = serializers.IntegerField(
        min_value=1,
        max_value=90,
        default=14,
        required=False,
    )

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unexpected_fields = set(data) - set(self.fields)
            if unexpected_fields:
                raise serializers.ValidationError({
                    field: ['This field is not allowed.']
                    for field in sorted(unexpected_fields)
                })
        return super().to_internal_value(data)

    def validate_question(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('Enter a question for the assistant.')
        return cleaned


class AssistantContextSummarySerializer(serializers.Serializer):
    business_name = serializers.CharField()
    role = serializers.CharField()
    total_products = serializers.IntegerField()
    low_stock_count = serializers.IntegerField()
    high_risk_count = serializers.IntegerField()
    products_needing_reorder = serializers.IntegerField()
    total_sales_revenue = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        required=False,
    )
    total_sales_count = serializers.IntegerField(required=False)


class AssistantChatResponseSerializer(serializers.Serializer):
    answer = serializers.CharField()
    mode = serializers.CharField()
    advisory_only = serializers.BooleanField()
    model = serializers.CharField()
    context_summary = AssistantContextSummarySerializer()
