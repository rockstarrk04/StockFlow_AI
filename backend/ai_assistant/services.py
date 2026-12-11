import json
import urllib.error
import urllib.request

from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied

from accounts.models import BusinessMembership
from analytics.forecasting import (
    DEFAULT_FORECAST_DAYS,
    DEFAULT_LOOKBACK_DAYS,
    get_demand_forecast,
)
from analytics.services import get_dashboard_summary, get_inventory_report

GEMINI_API_BASE_URL = 'https://generativelanguage.googleapis.com/v1beta/models'


class AIConfigurationError(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = (
        'AI assistant is not configured on the server. Set GEMINI_API_KEY in backend/.env.'
    )
    default_code = 'ai_not_configured'


class AIProviderError(APIException):
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = (
        'The AI service is temporarily unavailable. Please try again shortly.'
    )
    default_code = 'ai_provider_error'


def build_business_context(
    *,
    business,
    role,
    mode='general',
    lookback_days=DEFAULT_LOOKBACK_DAYS,
    forecast_days=DEFAULT_FORECAST_DAYS,
):
    is_admin = role == BusinessMembership.Role.ADMIN
    if mode == 'sales_summary' and not is_admin:
        raise PermissionDenied(
            'Sales revenue summaries are restricted to business Admins.'
        )

    low_stock_report = get_inventory_report(business.pk, low_stock_only=True)
    forecast = get_demand_forecast(
        business.pk,
        lookback_days=lookback_days,
        forecast_days=forecast_days,
    )

    low_stock_items = [
        {
            'name': row['name'],
            'sku': row['sku'],
            'category': row['category_name'],
            'quantity_on_hand': row['quantity_on_hand'],
            'reorder_level': row['reorder_level'],
        }
        for row in low_stock_report['rows'][:15]
    ]

    forecast_items = [
        {
            'name': item['name'],
            'sku': item['sku'],
            'sold_in_window': item['sold_in_window'],
            'avg_daily_demand': item['avg_daily_demand'],
            'estimated_demand': item['estimated_demand'],
            'current_stock': item['current_stock'],
            'reorder_level': item['reorder_level'],
            'days_of_stock_left': item['days_of_stock_left'],
            'stockout_risk': item['stockout_risk'],
            'recommended_reorder_qty': item['recommended_reorder_qty'],
        }
        for item in forecast['items'][:10]
    ]

    context = {
        'business_name': business.name,
        'mode': mode,
        'inventory_summary': {
            'total_active_products': forecast['total_products'],
            'low_stock_count': low_stock_report['low_stock_count'],
            'low_stock_items': low_stock_items,
        },
        'demand_forecast': {
            'method': forecast['method'],
            'lookback_days': forecast['lookback_days'],
            'forecast_days': forecast['forecast_days'],
            'window_start': forecast['window_start'],
            'window_end': forecast['window_end'],
            'high_risk_count': forecast['high_risk_count'],
            'at_risk_count': forecast['at_risk_count'],
            'products_needing_reorder': forecast['products_needing_reorder'],
            'prioritized_items': forecast_items,
        },
    }

    context_summary = {
        'business_name': business.name,
        'role': role,
        'total_products': forecast['total_products'],
        'low_stock_count': low_stock_report['low_stock_count'],
        'high_risk_count': forecast['high_risk_count'],
        'products_needing_reorder': forecast['products_needing_reorder'],
    }

    if is_admin:
        dashboard = get_dashboard_summary(business.pk)
        context['inventory_summary']['total_stock_value_cost'] = dashboard[
            'total_stock_value'
        ]
        context['sales_summary'] = {
            'total_sales_revenue': dashboard['total_sales_revenue'],
            'total_sales_count': dashboard['total_sales_count'],
            'total_units_sold': dashboard['total_units_sold'],
            'top_selling_products': dashboard['top_selling_products'],
            'recent_daily_sales': dashboard['sales_by_date'][-7:],
        }
        context_summary['total_sales_revenue'] = dashboard['total_sales_revenue']
        context_summary['total_sales_count'] = dashboard['total_sales_count']

    return context, context_summary


def build_prompt(*, question, mode, business_name, role, context):
    system_instruction = (
        f'You are StockFlow AI, a read-only operations assistant for "{business_name}". '
        'Follow these strict rules:\n'
        '1. Use ONLY the verified JSON business data provided in the prompt. '
        'Never invent product names, sales figures, or stock quantities.\n'
        '2. If requested data is missing or restricted for the user role '
        '(for example, financial revenue totals for Staff), state clearly that it is not available.\n'
        '3. You are strictly read-only and cannot modify stock or create transactions. '
        'Frame all reorder or operational suggestions as advisory recommendations.\n'
        '4. Give clear, concise, practical answers using bullet points when helpful.'
    )

    user_prompt = (
        f'Request mode: {mode}\n'
        f'Authenticated user role: {role}\n'
        f'Authorized business context (JSON):\n'
        f'{json.dumps(context, indent=2)}\n\n'
        f'User question:\n{question}'
    )
    return system_instruction, user_prompt


def call_gemini_api(*, system_instruction, user_prompt):
    api_key = getattr(settings, 'GEMINI_API_KEY', '').strip()
    if not api_key:
        raise AIConfigurationError()

    model = getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash')
    timeout = getattr(settings, 'AI_ASSISTANT_TIMEOUT_SECONDS', 20)
    url = f'{GEMINI_API_BASE_URL}/{model}:generateContent'

    payload = json.dumps({
        'systemInstruction': {'parts': [{'text': system_instruction}]},
        'contents': [{'role': 'user', 'parts': [{'text': user_prompt}]}],
        'generationConfig': {
            'temperature': 0.2,
            'maxOutputTokens': 700,
        },
    }).encode('utf-8')

    request = urllib.request.Request(
        url,
        data=payload,
        headers={
            'Content-Type': 'application/json',
            'x-goog-api-key': api_key,
        },
        method='POST',
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw_body = response.read().decode('utf-8')
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as error:
        raise AIProviderError() from error

    try:
        parsed = json.loads(raw_body)
        candidates = parsed['candidates']
        parts = candidates[0]['content']['parts']
        answer = ''.join(
            part.get('text', '') for part in parts if isinstance(part, dict)
        ).strip()
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
        raise AIProviderError() from error

    if not answer:
        raise AIProviderError()

    return answer, model


def ask_business_assistant(
    *,
    business,
    role,
    question,
    mode='general',
    lookback_days=DEFAULT_LOOKBACK_DAYS,
    forecast_days=DEFAULT_FORECAST_DAYS,
):
    context, context_summary = build_business_context(
        business=business,
        role=role,
        mode=mode,
        lookback_days=lookback_days,
        forecast_days=forecast_days,
    )
    system_instruction, user_prompt = build_prompt(
        question=question,
        mode=mode,
        business_name=business.name,
        role=role,
        context=context,
    )
    answer, model = call_gemini_api(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
    )
    return {
        'answer': answer,
        'mode': mode,
        'advisory_only': True,
        'model': model,
        'context_summary': context_summary,
    }
