import csv
from datetime import date
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import Coalesce, TruncDate
from django.http import HttpResponse
from rest_framework.exceptions import ValidationError

from inventory.models import Product
from orders.models import Sale, SaleItem

MONEY_OUTPUT_FIELD = DecimalField(max_digits=26, decimal_places=5)


def _format_money(value):
    amount = value if value is not None else Decimal('0.00')
    return f'{amount.quantize(Decimal("0.01"))}'


def _format_quantity(value):
    quantity = value if value is not None else Decimal('0.000')
    return f'{quantity.quantize(Decimal("0.001"))}'


def parse_date_range(query_params):
    start_raw = query_params.get('start_date')
    end_raw = query_params.get('end_date')
    errors = {}
    start_date = None
    end_date = None

    if start_raw:
        try:
            start_date = date.fromisoformat(start_raw)
        except ValueError:
            errors['start_date'] = 'Use YYYY-MM-DD format.'

    if end_raw:
        try:
            end_date = date.fromisoformat(end_raw)
        except ValueError:
            errors['end_date'] = 'Use YYYY-MM-DD format.'

    if errors:
        raise ValidationError(errors)

    if start_date and end_date and start_date > end_date:
        raise ValidationError({
            'end_date': 'End date must be on or after start date.'
        })

    return start_date, end_date


def parse_bool_param(query_params, name, default=False):
    raw_value = query_params.get(name)
    if raw_value is None:
        return default

    normalized = raw_value.strip().lower()
    if normalized not in {'true', 'false'}:
        raise ValidationError({name: 'Expected "true" or "false".'})
    return normalized == 'true'


def _filter_sales_queryset(queryset, date_field, start_date, end_date):
    if start_date is not None:
        queryset = queryset.filter(**{f'{date_field}__date__gte': start_date})
    if end_date is not None:
        queryset = queryset.filter(**{f'{date_field}__date__lte': end_date})
    return queryset


def get_dashboard_summary(business_id, start_date=None, end_date=None):
    active_products = Product.objects.filter(
        business_id=business_id,
        is_archived=False,
    )
    stock_value_expr = ExpressionWrapper(
        F('quantity_on_hand') * F('cost_price'),
        output_field=MONEY_OUTPUT_FIELD,
    )
    product_totals = active_products.aggregate(
        total_products=Count('id'),
        total_stock_value=Coalesce(Sum(stock_value_expr), Decimal('0.00')),
        low_stock_count=Count(
            'id',
            filter=Q(quantity_on_hand__lte=F('reorder_level')),
        ),
    )

    sale_items = _filter_sales_queryset(
        SaleItem.objects.filter(sale__business_id=business_id),
        'sale__created_at',
        start_date,
        end_date,
    )
    sales = _filter_sales_queryset(
        Sale.objects.filter(business_id=business_id),
        'created_at',
        start_date,
        end_date,
    )

    revenue_expr = ExpressionWrapper(
        F('quantity') * F('unit_price'),
        output_field=MONEY_OUTPUT_FIELD,
    )
    sales_totals = sale_items.aggregate(
        total_revenue=Coalesce(Sum(revenue_expr), Decimal('0.00')),
        total_units_sold=Coalesce(Sum('quantity'), Decimal('0.000')),
    )

    top_selling_rows = (
        sale_items.values('product_id', 'product__name', 'product__sku')
        .annotate(
            units_sold=Coalesce(Sum('quantity'), Decimal('0.000')),
            revenue=Coalesce(Sum(revenue_expr), Decimal('0.00')),
        )
        .order_by('-units_sold', '-revenue', 'product__name')[:5]
    )

    sales_by_date_rows = (
        sale_items.annotate(date=TruncDate('sale__created_at'))
        .values('date')
        .annotate(
            revenue=Coalesce(Sum(revenue_expr), Decimal('0.00')),
            sales_count=Count('sale_id', distinct=True),
        )
        .order_by('date')
    )

    category_rows = (
        active_products.values('category_id', 'category__name')
        .annotate(
            product_count=Count('id'),
            stock_value=Coalesce(Sum(stock_value_expr), Decimal('0.00')),
        )
        .order_by('-stock_value', 'category__name')
    )

    low_stock_rows = (
        active_products.select_related('category')
        .filter(quantity_on_hand__lte=F('reorder_level'))
        .order_by('quantity_on_hand', 'name')[:10]
    )

    return {
        'start_date': start_date.isoformat() if start_date else None,
        'end_date': end_date.isoformat() if end_date else None,
        'total_products': product_totals['total_products'],
        'total_stock_value': _format_money(product_totals['total_stock_value']),
        'low_stock_count': product_totals['low_stock_count'],
        'total_sales_revenue': _format_money(sales_totals['total_revenue']),
        'total_sales_count': sales.count(),
        'total_units_sold': _format_quantity(sales_totals['total_units_sold']),
        'top_selling_products': [
            {
                'product_id': row['product_id'],
                'name': row['product__name'],
                'sku': row['product__sku'],
                'units_sold': _format_quantity(row['units_sold']),
                'revenue': _format_money(row['revenue']),
            }
            for row in top_selling_rows
        ],
        'sales_by_date': [
            {
                'date': row['date'].isoformat(),
                'revenue': _format_money(row['revenue']),
                'sales_count': row['sales_count'],
            }
            for row in sales_by_date_rows
        ],
        'stock_by_category': [
            {
                'category_id': row['category_id'],
                'category_name': row['category__name'] or 'Uncategorized',
                'product_count': row['product_count'],
                'stock_value': _format_money(row['stock_value']),
            }
            for row in category_rows
        ],
        'low_stock_products': [
            {
                'id': product.pk,
                'name': product.name,
                'sku': product.sku,
                'category_name': (
                    product.category.name if product.category else 'Uncategorized'
                ),
                'quantity_on_hand': _format_quantity(product.quantity_on_hand),
                'reorder_level': _format_quantity(product.reorder_level),
            }
            for product in low_stock_rows
        ],
    }


def get_inventory_report(business_id, low_stock_only=False):
    products = Product.objects.filter(
        business_id=business_id,
        is_archived=False,
    ).select_related('category')
    if low_stock_only:
        products = products.filter(quantity_on_hand__lte=F('reorder_level'))
    products = products.order_by('name', 'id')

    rows = []
    total_stock_value = Decimal('0.00')
    total_retail_value = Decimal('0.00')
    low_stock_count = 0

    for product in products:
        stock_value = product.quantity_on_hand * product.cost_price
        retail_value = product.quantity_on_hand * product.selling_price
        is_low_stock = product.quantity_on_hand <= product.reorder_level
        total_stock_value += stock_value
        total_retail_value += retail_value
        if is_low_stock:
            low_stock_count += 1

        rows.append({
            'id': product.pk,
            'name': product.name,
            'sku': product.sku,
            'category_name': (
                product.category.name if product.category else 'Uncategorized'
            ),
            'quantity_on_hand': _format_quantity(product.quantity_on_hand),
            'reorder_level': _format_quantity(product.reorder_level),
            'cost_price': _format_money(product.cost_price),
            'selling_price': _format_money(product.selling_price),
            'stock_value': _format_money(stock_value),
            'retail_value': _format_money(retail_value),
            'is_low_stock': is_low_stock,
        })

    return {
        'low_stock_only': low_stock_only,
        'total_products': len(rows),
        'low_stock_count': low_stock_count,
        'total_stock_value': _format_money(total_stock_value),
        'total_retail_value': _format_money(total_retail_value),
        'rows': rows,
    }


def get_sales_report(business_id, start_date=None, end_date=None):
    sale_items = _filter_sales_queryset(
        SaleItem.objects.filter(sale__business_id=business_id),
        'sale__created_at',
        start_date,
        end_date,
    )
    revenue_expr = ExpressionWrapper(
        F('quantity') * F('unit_price'),
        output_field=MONEY_OUTPUT_FIELD,
    )
    totals = sale_items.aggregate(
        total_revenue=Coalesce(Sum(revenue_expr), Decimal('0.00')),
        total_units_sold=Coalesce(Sum('quantity'), Decimal('0.000')),
    )

    product_rows = (
        sale_items.values('product_id', 'product__name', 'product__sku')
        .annotate(
            units_sold=Coalesce(Sum('quantity'), Decimal('0.000')),
            revenue=Coalesce(Sum(revenue_expr), Decimal('0.00')),
        )
        .order_by('-revenue', '-units_sold', 'product__name')
    )

    sales = (
        _filter_sales_queryset(
            Sale.objects.filter(business_id=business_id),
            'created_at',
            start_date,
            end_date,
        )
        .select_related('customer')
        .prefetch_related('items')
        .order_by('-created_at', '-id')
    )

    sale_rows = []
    for sale in sales:
        items = list(sale.items.all())
        sale_total = sum(
            (item.quantity * item.unit_price for item in items),
            Decimal('0.00'),
        )
        sale_rows.append({
            'id': sale.pk,
            'created_at': sale.created_at,
            'customer_name': (
                sale.customer.name if sale.customer else 'Walk-in / no customer'
            ),
            'item_count': len(items),
            'total_amount': _format_money(sale_total),
        })

    return {
        'start_date': start_date.isoformat() if start_date else None,
        'end_date': end_date.isoformat() if end_date else None,
        'total_sales_count': len(sale_rows),
        'total_units_sold': _format_quantity(totals['total_units_sold']),
        'total_revenue': _format_money(totals['total_revenue']),
        'product_breakdown': [
            {
                'product_id': row['product_id'],
                'name': row['product__name'],
                'sku': row['product__sku'],
                'units_sold': _format_quantity(row['units_sold']),
                'revenue': _format_money(row['revenue']),
            }
            for row in product_rows
        ],
        'sales': sale_rows,
    }


def sanitize_csv_cell(value):
    text = '' if value is None else str(value)
    if text and text[0] in {'=', '+', '-', '@', '\t', '\r'}:
        return f"'{text}"
    return text


def build_csv_response(filename, headers, rows):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([sanitize_csv_cell(cell) for cell in row])
    return response
