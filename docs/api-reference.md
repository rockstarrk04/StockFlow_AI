# StockFlow AI API Reference

This document describes the API endpoints currently implemented in the backend (`23` OpenAPI paths). Use `base_url` in Postman for the running server, for example `http://127.0.0.1:8000`.

- Machine-readable OpenAPI schema: `GET /api/schema/`
- Interactive Swagger UI: `GET /api/docs/`

## Postman Setup

Suggested environment variables:

| Variable | Example |
| --- | --- |
| `base_url` | `http://127.0.0.1:8000` |
| `business_id` | Set from registration, login, or `/api/accounts/me/` |
| `category_id` | Set from a category response |
| `product_id` | Set from a product response |
| `supplier_id` | Set from a supplier response |
| `customer_id` | Set from a customer response |
| `purchase_id` | Set from a purchase response |
| `sale_id` | Set from a sale response |
| `csrf_token` | Set from `GET /api/accounts/login/`, `POST /api/accounts/login/`, or `GET /api/accounts/me/` |

For browser-style session authentication, first call `GET {{base_url}}/api/accounts/login/`. Keep the returned CSRF cookie in Postman's cookie jar and send `csrf_token` in the `X-CSRFToken` header on login `POST` and all subsequent `POST`, `PUT`, `PATCH`, and `DELETE` requests. Keep the `sessionid` cookie set by login as well.

Registration is public and does not create a login session; log in after registering.

## Accounts and Authentication

| Method | Path | Permission | Purpose | Request fields |
| --- | --- | --- | --- | --- |
| `POST` | `/api/accounts/register/` | `AllowAny` | Create an owner account, business, and initial `admin` membership | Required: `username`, `password`, `business_name`. Optional: `email`. |
| `GET` | `/api/accounts/login/` | `AllowAny` | Obtain a CSRF token and cookie before login | None. |
| `POST` | `/api/accounts/login/` | `AllowAny` + CSRF | Establish a Django session | Required: `username`, `password`. |
| `GET` | `/api/accounts/me/` | `IsAuthenticated` | Verify and restore the current session | None. |
| `POST` | `/api/accounts/logout/` | `IsAuthenticated` + CSRF | Invalidate the current session | None. |

### Register (`POST /api/accounts/register/`)

```json
{
  "username": "owner1",
  "password": "use-a-strong-password",
  "business_name": "Example Store",
  "email": "owner@example.com"
}
```

Returns `201 Created` with `user` (`id`, `username`, `email`), `business` (`id`, `name`), and `role` (`"admin"`). Extra or client-supplied fields (such as `role` or `business_id`) and weak/duplicate inputs return `400 Bad Request`.

### Log In (`GET` then `POST /api/accounts/login/`)

1. `GET /api/accounts/login/` returns `200 OK` with `{"csrf_token": "..."}` and sets the CSRF cookie.
2. `POST /api/accounts/login/` with `X-CSRFToken` and JSON `{"username": "...", "password": "..."}` returns `200 OK` with `user`, `memberships` (ordered by `business_id`), and refreshed `csrf_token`, and sets the `sessionid` cookie. Invalid or inactive credentials return `401 Unauthorized` (`{"detail": "Invalid username or password."}`).

### Current Session (`GET /api/accounts/me/`)

Returns `200 OK` with the same `user`, `memberships`, and `csrf_token` structure for an authenticated session, or `403 Forbidden` when unauthenticated or expired.

### Log Out (`POST /api/accounts/logout/`)

Requires an authenticated session and `X-CSRFToken`. Returns `204 No Content` and clears the current browser session.

## Business-Scoped Catalog and Contact Routes

All paths below are prefixed with `/api/businesses/{{business_id}}/`. Reads, creates, and updates require `IsBusinessMember` (Admin or Staff). `DELETE` requires `IsBusinessAdmin` and archives the record (`is_archived = true`, returning `204 No Content`) instead of deleting it.

| Resource | Collection path | Detail path |
| --- | --- | --- |
| Categories | `/categories/` | `/categories/{{category_id}}/` |
| Products | `/products/` | `/products/{{product_id}}/` |
| Suppliers | `/suppliers/` | `/suppliers/{{supplier_id}}/` |
| Customers | `/customers/` | `/customers/{{customer_id}}/` |

Supported methods:
- Collection: `GET` (list), `POST` (create)
- Detail: `GET` (retrieve), `PUT` (replace), `PATCH` (partial update), `DELETE` (Admin-only archive)

### Writable Fields

Unexpected or response-only fields (`id`, `business`, `is_archived`, `created_at`, `updated_at`, and `quantity_on_hand` on products) are rejected with `400 Bad Request`.

| Resource | Required fields | Optional writable fields | Validation notes |
| --- | --- | --- | --- |
| Category | `name` | — | Max 100 characters. |
| Product | `name`, `sku` | `category`, `description`, `cost_price`, `selling_price`, `reorder_level` | `sku` max 100 chars and unique per business (`400` on duplicate). `category` must be `null` or an active category in the same business. Prices (`2` decimals) and `reorder_level` (`3` decimals) must be `>= 0`. `quantity_on_hand` is read-only. |
| Supplier | `name` | — | Max 255 characters. |
| Customer | `name` | — | Max 255 characters. |

### List Query Parameters

| Parameter | Applies to | Behavior |
| --- | --- | --- |
| `search` | Categories, Products, Suppliers, Customers | Searches `name` (plus `sku`, `description`, `category__name` for Products). |
| `category` | Products | Positive integer category ID filter (`400` on invalid input). |
| `is_archived` | Categories, Products, Suppliers, Customers | `"true"` or `"false"`, defaulting to `"false"` (`400` on other values). |
| `page` | Categories, Products, Suppliers, Customers | Page number (`count`, `next`, `previous`, `results`). |
| `page_size` | Categories, Products, Suppliers, Customers | Default `20`, max `100`. |

## Purchases and Sales

Prefixed with `/api/businesses/{{business_id}}/`. Requires `IsBusinessMember`. Transactions are immutable (`PUT`, `PATCH`, and `DELETE` return `405 Method Not Allowed`).

| Method | Path | Purpose | Notes |
| --- | --- | --- | --- |
| `GET` | `/purchases/` | List purchases | Paginated (`InventoryPagination`). Supports `?search=` (supplier name, product name, or SKU). |
| `GET` | `/purchases/{{purchase_id}}/` | Retrieve purchase | Returns `id`, `business`, `supplier`, `supplier_name`, `created_at`, `item_count`, `total_amount`, and `items` (`product`, `product_name`, `product_sku`, `quantity`, `unit_cost`, `line_total`). |
| `POST` | `/purchases/` | Record a purchase | Body: nonempty `items` (`product`, `quantity > 0`, `unit_cost >= 0`), optional `supplier`. |
| `GET` | `/sales/` | List sales | Paginated (`InventoryPagination`). Supports `?search=` (customer name, product name, or SKU). |
| `GET` | `/sales/{{sale_id}}/` | Retrieve sale | Returns `id`, `business`, `customer`, `customer_name`, `created_at`, `item_count`, `total_amount`, and `items` (`product`, `product_name`, `product_sku`, `quantity`, `unit_price`, `line_total`). |
| `POST` | `/sales/` | Record a sale | Body: nonempty `items` (`product`, `quantity > 0`, `unit_price >= 0`), optional `customer`. |

All referenced products and optional contacts must be active and belong to the URL business. Creation executes inside `transaction.atomic()`, locks affected products in ascending ID order (`select_for_update()`), records `StockMovement` deltas, and rejects insufficient-stock sales (`400`).

## Analytics, Reports, CSV Exports, and Demand Forecasting (Admin Only)

Prefixed with `/api/businesses/{{business_id}}/`. All routes below require `IsBusinessAdmin` (`403` for Staff and non-members).

| Method | Path | Purpose | Query parameters |
| --- | --- | --- | --- |
| `GET` | `/analytics/dashboard/` | KPI totals (`total_products`, `total_stock_value`, `low_stock_count`, `total_sales_revenue`, `total_sales_count`, `total_units_sold`), `top_selling_products`, `sales_by_date`, `stock_by_category`, `low_stock_products` | Optional `start_date`, `end_date` (`YYYY-MM-DD`; `400` if malformed or `start_date > end_date`). |
| `GET` | `/analytics/inventory-report/` | Active inventory valuation (`cost_price` and `selling_price`) and low-stock summary | Optional `low_stock_only` (`true` or `false`). |
| `GET` | `/analytics/inventory-report/export/` | Download inventory report CSV (`text/csv`, formula-escaped) | Optional `low_stock_only` (`true` or `false`). |
| `GET` | `/analytics/sales-report/` | Sales totals, product breakdown, and sale order rows | Optional `start_date`, `end_date` (`YYYY-MM-DD`). |
| `GET` | `/analytics/sales-report/export/` | Download sales report CSV (`text/csv`, formula-escaped) | Optional `start_date`, `end_date` (`YYYY-MM-DD`). |
| `GET` | `/analytics/forecast/` | Advisory moving-average demand forecast, stockout risk (`high`, `medium`, `low`), and reorder recommendations | Optional `lookback_days` (`1–365`, default `30`) and `forecast_days` (`1–90`, default `14`). |

## AI Business Assistant

Prefixed with `/api/businesses/{{business_id}}/`.

| Method | Path | Permission & Throttling | Purpose | Request body & responses |
| --- | --- | --- | --- | --- |
| `POST` | `/ai-assistant/chat/` | `IsBusinessMember`, `X-CSRFToken`, `ScopedRateThrottle` (`ai_assistant`, default `20/hour`) | Read-only Gemini-powered explanations grounded on authorized business data | Required: `question` (1–1000 non-blank chars). Optional: `mode` (`general`, `sales_summary` [Admin only, `403` for Staff], `low_stock`, `forecast_explain`), `lookback_days` (`1–365`), `forecast_days` (`1–90`). Returns `200` (`answer`, `mode`, `advisory_only`, `model`, `context_summary`), `400`, `403`, `429`, `502` (provider error), or `503` (missing `GEMINI_API_KEY`). |

## Schema and Scope Note

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/schema/` | OpenAPI 3 schema JSON/YAML |
| `GET` | `/api/docs/` | Swagger UI |

Only the routes documented above and the Django admin site (`/admin/`) are implemented.
