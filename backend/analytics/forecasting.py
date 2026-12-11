from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from inventory.models import Product
from orders.models import SaleItem

DEFAULT_LOOKBACK_DAYS = 30
DEFAULT_FORECAST_DAYS = 14
RISK_RANK = {'high': 0, 'medium': 1, 'low': 2}


def _quantize_qty(value):
    return value.quantize(Decimal('0.001'), rounding=ROUND_HALF_UP)


def _format_qty(value):
    return f'{_quantize_qty(value)}'


def parse_positive_int_param(query_params, name, default, *, min_value=1, max_value=365):
    raw_value = query_params.get(name)
    if raw_value is None or raw_value == '':
        return default

    try:
        parsed = int(raw_value)
    except (TypeError, ValueError) as error:
        raise ValidationError({name: f'Must be a whole number between {min_value} and {max_value}.'}) from error

    if parsed < min_value or parsed > max_value:
        raise ValidationError({
            name: f'Must be between {min_value} and {max_value}.'
        })
    return parsed


def calculate_product_forecast(
    *,
    total_sold_in_window,
    current_stock,
    reorder_level,
    lookback_days,
    forecast_days,
):
    """Compute moving-average demand, stockout risk, and reorder recommendation."""
    sold = Decimal(total_sold_in_window)
    stock = Decimal(current_stock)
    reorder = Decimal(reorder_level)
    lookback = Decimal(lookback_days)
    horizon = Decimal(forecast_days)

    avg_daily_demand = _quantize_qty(sold / lookback)
    estimated_demand = _quantize_qty((sold * horizon) / lookback)

    if avg_daily_demand > Decimal('0.000'):
        days_of_stock_left = (stock / avg_daily_demand).quantize(
            Decimal('0.1'),
            rounding=ROUND_HALF_UP,
        )
    else:
        days_of_stock_left = None

    projected_shortfall = max(Decimal('0.000'), estimated_demand - stock)
    target_stock = estimated_demand + reorder
    recommended_reorder_qty = _quantize_qty(max(Decimal('0.000'), target_stock - stock))

    if estimated_demand > stock or (stock <= Decimal('0.000') and estimated_demand > Decimal('0.000')):
        stockout_risk = 'high'
    elif stock <= reorder or (stock - estimated_demand) <= reorder:
        stockout_risk = 'medium'
    else:
        stockout_risk = 'low'

    return {
        'sold_in_window': _quantize_qty(sold),
        'avg_daily_demand': avg_daily_demand,
        'estimated_demand': estimated_demand,
        'projected_shortfall': _quantize_qty(projected_shortfall),
        'days_of_stock_left': days_of_stock_left,
        'stockout_risk': stockout_risk,
        'recommended_reorder_qty': recommended_reorder_qty,
    }


def get_historical_sales_by_product(
    business_id,
    *,
    lookback_days=DEFAULT_LOOKBACK_DAYS,
    as_of_date=None,
):
    end_date = as_of_date or timezone.localdate()
    start_date = end_date - timedelta(days=lookback_days - 1)

    rows = (
        SaleItem.objects.filter(
            sale__business_id=business_id,
            sale__created_at__date__gte=start_date,
            sale__created_at__date__lte=end_date,
            product__is_archived=False,
        )
        .values('product_id')
        .annotate(total_sold=Coalesce(Sum('quantity'), Decimal('0.000')))
    )
    return {row['product_id']: row['total_sold'] for row in rows}, start_date, end_date


def get_demand_forecast(
    business_id,
    *,
    lookback_days=DEFAULT_LOOKBACK_DAYS,
    forecast_days=DEFAULT_FORECAST_DAYS,
    as_of_date=None,
):
    sales_by_product, window_start, window_end = get_historical_sales_by_product(
        business_id,
        lookback_days=lookback_days,
        as_of_date=as_of_date,
    )
    products = (
        Product.objects.filter(business_id=business_id, is_archived=False)
        .select_related('category')
        .order_by('name', 'id')
    )

    items = []
    high_risk_count = 0
    at_risk_count = 0
    products_needing_reorder = 0
    total_estimated_demand = Decimal('0.000')
    total_recommended_reorder_qty = Decimal('0.000')

    for product in products:
        sold_in_window = sales_by_product.get(product.pk, Decimal('0.000'))
        metrics = calculate_product_forecast(
            total_sold_in_window=sold_in_window,
            current_stock=product.quantity_on_hand,
            reorder_level=product.reorder_level,
            lookback_days=lookback_days,
            forecast_days=forecast_days,
        )

        if metrics['stockout_risk'] == 'high':
            high_risk_count += 1
        if metrics['stockout_risk'] in {'high', 'medium'}:
            at_risk_count += 1
        if metrics['recommended_reorder_qty'] > Decimal('0.000'):
            products_needing_reorder += 1

        total_estimated_demand += metrics['estimated_demand']
        total_recommended_reorder_qty += metrics['recommended_reorder_qty']

        items.append({
            'product_id': product.pk,
            'name': product.name,
            'sku': product.sku,
            'category_name': (
                product.category.name if product.category else 'Uncategorized'
            ),
            'current_stock': _format_qty(product.quantity_on_hand),
            'reorder_level': _format_qty(product.reorder_level),
            'sold_in_window': _format_qty(metrics['sold_in_window']),
            'avg_daily_demand': _format_qty(metrics['avg_daily_demand']),
            'estimated_demand': _format_qty(metrics['estimated_demand']),
            'projected_shortfall': _format_qty(metrics['projected_shortfall']),
            'days_of_stock_left': (
                f"{metrics['days_of_stock_left']}"
                if metrics['days_of_stock_left'] is not None
                else None
            ),
            'stockout_risk': metrics['stockout_risk'],
            'recommended_reorder_qty': _format_qty(
                metrics['recommended_reorder_qty']
            ),
        })

    items.sort(
        key=lambda item: (
            RISK_RANK[item['stockout_risk']],
            -Decimal(item['recommended_reorder_qty']),
            item['name'].lower(),
        )
    )

    return {
        'advisory_only': True,
        'method': 'simple_moving_average',
        'lookback_days': lookback_days,
        'forecast_days': forecast_days,
        'window_start': window_start.isoformat(),
        'window_end': window_end.isoformat(),
        'total_products': len(items),
        'high_risk_count': high_risk_count,
        'at_risk_count': at_risk_count,
        'products_needing_reorder': products_needing_reorder,
        'total_estimated_demand': _format_qty(total_estimated_demand),
        'total_recommended_reorder_qty': _format_qty(
            total_recommended_reorder_qty
        ),
        'items': items,
    }
