# StockFlow AI API Reference

This reference covers the API routes currently implemented in the backend. Use the `base_url` Postman variable for the running server, for example `http://127.0.0.1:8000`.

The machine-readable OpenAPI schema is available at `GET /api/schema/`, and Swagger UI is available at `GET /api/docs/`.

## Postman setup

Suggested environment variables:

| Variable | Example |
| --- | --- |
| `base_url` | `http://127.0.0.1:8000` |
| `business_id` | Set from registration or login |
| `category_id` | Set from a category response |
| `product_id` | Set from a product response |
| `supplier_id` | Set from a supplier response |
| `customer_id` | Set from a customer response |
| `csrf_token` | Set from the login GET response |

For browser-style session authentication, first call `GET {{base_url}}/api/accounts/login/`. Keep the returned CSRF cookie in Postman's cookie jar and send the returned `csrf_token` as the `X-CSRFToken` header on the login POST and subsequent authenticated POST, PUT, PATCH, and DELETE requests. Keep the session cookie returned by a successful login as well. If Postman does not manage cookies automatically, copy the cookies from the response into the `Cookie` header.

Registration is public and does not create a login session. Log in after registering.

## Accounts and authentication

| Method | Path | Purpose | Request fields |
| --- | --- | --- | --- |
| `POST` | `/api/accounts/register/` | Create an owner account, business, and initial Admin membership | Required: `username`, `password`, `business_name`. Optional: `email`. |
| `GET` | `/api/accounts/login/` | Obtain a CSRF token before login | No body. |
| `POST` | `/api/accounts/login/` | Establish a Django session | Required: `username`, `password`. |
| `GET` | `/api/accounts/me/` | Verify and restore the current session | No body. Requires an authenticated session. |
| `POST` | `/api/accounts/logout/` | End the current session | No body. Requires an authenticated session and CSRF token. |

### Register

```http
POST {{base_url}}/api/accounts/register/
Content-Type: application/json
```

```json
{
  "username": "owner1",
  "password": "use-a-strong-password",
  "business_name": "Example Store",
  "email": "owner@example.com"
}
```

Expected success: `201 Created`, with safe `user`, `business`, and `role` fields. The response does not include the password or an authentication token. The server assigns the `admin` role; do not send a role or business ID. Invalid or extra fields are rejected with `400 Bad Request`.

### Get CSRF token and log in

First:

```http
GET {{base_url}}/api/accounts/login/
```

Expected success: `200 OK` with `{"csrf_token": "..."}` and a CSRF cookie.

Then:

```http
POST {{base_url}}/api/accounts/login/
Content-Type: application/json
X-CSRFToken: {{csrf_token}}
```

```json
{
  "username": "owner1",
  "password": "use-a-strong-password"
}
```

Expected success: `200 OK`, a Django session cookie, and a response containing `user`, `memberships`, and a refreshed `csrf_token`. Invalid credentials return `401 Unauthorized`.

### Restore the current session

```http
GET {{base_url}}/api/accounts/me/
Cookie: sessionid={{session_cookie}}
```

Expected success: `200 OK` with the same safe `user`, ordered `memberships`, and current `csrf_token` fields as the login response. The endpoint requires an authenticated Django session; an anonymous request is rejected.

### Log out

```http
POST {{base_url}}/api/accounts/logout/
X-CSRFToken: {{csrf_token}}
```

Send the current session cookie. Expected success: `204 No Content`.

## Business-scoped catalog and contact routes

All paths below are prefixed with `/api/businesses/{{business_id}}/`. They require a session for a member of that business. Admin and Staff can list, create, retrieve, and update records. Only Admin can use `DELETE`; it archives the record rather than permanently deleting it.

| Resource | Collection path | Detail path |
| --- | --- | --- |
| Categories | `/categories/` | `/categories/{{category_id}}/` |
| Products | `/products/` | `/products/{{product_id}}/` |
| Suppliers | `/suppliers/` | `/suppliers/{{supplier_id}}/` |
| Customers | `/customers/` | `/customers/{{customer_id}}/` |

### Methods

| Method | Collection | Detail | Body |
| --- | --- | --- | --- |
| `GET` | List records | Retrieve one record | None |
| `POST` | Create a record | Not supported | JSON with the writable fields listed below |
| `PUT` | Not supported | Replace/update a record | JSON with the writable fields listed below |
| `PATCH` | Not supported | Partially update a record | JSON with one or more writable fields |
| `DELETE` | Not supported | Archive a record (Admin only) | None |

### Writable fields

Do not submit response-only fields such as `id`, `business`, `is_archived`, `created_at`, or `updated_at`. The business is taken from the URL and assigned by the server.

| Resource | Required fields | Optional writable fields | Notes |
| --- | --- | --- | --- |
| Category | `name` | — | Category names are limited to 100 characters. |
| Product | `name`, `sku` | `category`, `description`, `cost_price`, `selling_price`, `reorder_level` | `category` is a category ID from the same business or `null`. Prices default to `0.00`; `reorder_level` defaults to `0`. Prices and reorder level cannot be negative. `quantity_on_hand` is read-only and is rejected if submitted. |
| Supplier | `name` | — | Supplier names are limited to 255 characters. |
| Customer | `name` | — | Customer names are limited to 255 characters. |

Example product body:

```json
{
  "category": 1,
  "name": "Coffee Beans",
  "sku": "COFFEE-001",
  "description": "Medium roast",
  "cost_price": "8.50",
  "selling_price": "12.00",
  "reorder_level": "5.000"
}
```

Example category body:

```json
{
  "name": "Beverages"
}
```

Example supplier/customer body:

```json
{
  "name": "Example Trading"
}
```

### List query parameters

| Parameter | Resources | Behavior |
| --- | --- | --- |
| `search` | Categories, products, suppliers, customers | Searches category/supplier/customer names. Products search name, SKU, description, and category name. |
| `category` | Products | Filter by category ID. |
| `is_archived` | Categories, products, suppliers, customers | `true` or `false`. Defaults to `false` (active records only). |
| `page` | Categories, products, suppliers, customers | Page number; default page size is 20. |
| `page_size` | Categories, products, suppliers, customers | Requested page size, capped at 100. |

Example:

```http
GET {{base_url}}/api/businesses/{{business_id}}/products/?search=coffee&category={{category_id}}&is_archived=false&page=1&page_size=20
```

Collection responses are paginated and contain `count`, `next`, `previous`, and `results`.

## Purchases and sales

These routes require an authenticated Admin or Staff member of the business. Listing, detail, and creation are implemented; update and delete routes are not supported because recorded transactions are immutable in the MVP.

| Method | Path | Purpose | Required / query / body notes |
| --- | --- | --- | --- |
| `GET` | `/api/businesses/{{business_id}}/purchases/` | List purchases | Supports `?search=` (supplier, product name, or SKU), `?page=`, `?page_size=`. |
| `GET` | `/api/businesses/{{business_id}}/purchases/{{purchase_id}}/` | Retrieve purchase details | Returns header, `supplier_name`, `item_count`, `total_amount`, and line-item snapshots with `line_total`. |
| `POST` | `/api/businesses/{{business_id}}/purchases/` | Record a purchase | Body: `items` (`product`, `quantity`, `unit_cost`), optional `supplier`. |
| `GET` | `/api/businesses/{{business_id}}/sales/` | List sales | Supports `?search=` (customer, product name, or SKU), `?page=`, `?page_size=`. |
| `GET` | `/api/businesses/{{business_id}}/sales/{{sale_id}}/` | Retrieve sale details | Returns header, `customer_name`, `item_count`, `total_amount`, and line-item snapshots with `line_total`. |
| `POST` | `/api/businesses/{{business_id}}/sales/` | Record a sale | Body: `items` (`product`, `quantity`, `unit_price`), optional `customer`. |

`items` must be a non-empty array. `quantity` must be positive, with up to three decimal places. Costs and prices must be nonnegative, with up to two decimal places. `supplier` and `customer` are IDs from the same business, or `null`. Every product must be active and belong to the URL business. Sales cannot exceed available stock.

Example purchase:

```http
POST {{base_url}}/api/businesses/{{business_id}}/purchases/
Content-Type: application/json
X-CSRFToken: {{csrf_token}}
```

```json
{
  "supplier": 1,
  "items": [
    {
      "product": 1,
      "quantity": "10.000",
      "unit_cost": "8.50"
    }
  ]
}
```

Example sale:

```http
POST {{base_url}}/api/businesses/{{business_id}}/sales/
Content-Type: application/json
X-CSRFToken: {{csrf_token}}
```

```json
{
  "customer": 1,
  "items": [
    {
      "product": 1,
      "quantity": "2.000",
      "unit_price": "12.00"
    }
  ]
}
```

Expected success: `201 Created` with the transaction and line-item details. A purchase increases stock; a sale decreases stock. Both save the transaction, line items, stock changes, and stock movements atomically. Submitted line-item cost/price values are stored as historical snapshots.

## Analytics, reports, and CSV exports (Admin only)

All paths below require an authenticated **Admin** membership (`IsBusinessAdmin`); Staff members and non-members receive `403 Forbidden`.

| Method | Path | Purpose | Query parameters |
| --- | --- | --- | --- |
| `GET` | `/api/businesses/{{business_id}}/analytics/dashboard/` | Dashboard KPIs, chart series, top sellers, and low-stock items | Optional `start_date` and `end_date` (`YYYY-MM-DD`). |
| `GET` | `/api/businesses/{{business_id}}/analytics/inventory-report/` | Active product inventory and cost/retail valuation report | Optional `low_stock_only` (`true` or `false`). |
| `GET` | `/api/businesses/{{business_id}}/analytics/inventory-report/export/` | Download inventory report as CSV | Optional `low_stock_only` (`true` or `false`). |
| `GET` | `/api/businesses/{{business_id}}/analytics/sales-report/` | Period sales totals, product breakdown, and sale rows | Optional `start_date` and `end_date` (`YYYY-MM-DD`). |
| `GET` | `/api/businesses/{{business_id}}/analytics/sales-report/export/` | Download sales report as CSV | Optional `start_date` and `end_date` (`YYYY-MM-DD`). |
| `GET` | `/api/businesses/{{business_id}}/analytics/forecast/` | Advisory moving-average demand forecast and reorder quantities | Optional `lookback_days` (`1–365`, default `30`) and `forecast_days` (`1–90`, default `14`). Read-only. |

## AI Business Assistant

| Method | Path | Purpose | Request / access notes |
| --- | --- | --- | --- |
| `POST` | `/api/businesses/{{business_id}}/ai-assistant/chat/` | Read-only AI explanations grounded on authorized business data | Requires `IsBusinessMember` and `X-CSRFToken`. Body: `question` (required, max 1000 chars), optional `mode` (`general`, `sales_summary` [Admin only], `low_stock`, `forecast_explain`), `lookback_days`, `forecast_days`. Rate-limited (`20/hour` default). |

## API schema and interactive documentation

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/schema/` | Return the OpenAPI schema. |
| `GET` | `/api/docs/` | Open Swagger UI. |

## Not currently available

The following are requirements or future work, not implemented API routes: transaction correction or cancellation, stock-movement history, business-member management, and business settings. The Django admin site at `/admin/` is separate from the documented application API.
