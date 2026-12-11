# Day 12 — Dashboard and Reports

## 1. Today's Objective

Build the Admin-only analytics APIs, KPI cards, Recharts visualizations, inventory and sales reports, and CSV export workflows, and connect them to the React dashboard and reports screens.

## 2. Concepts to Learn

- **Database aggregation:** Computing totals, counts, and grouped summaries directly inside PostgreSQL instead of loading every row into Python memory.
- **Django ORM aggregation:** Using `.aggregate(...)` for single-object summary totals (`total_products`, `total_stock_value`, `low_stock_count`, `total_sales_revenue`) and `.values(...).annotate(...)` for grouped summaries (`top_selling_products`, `sales_by_date`, `stock_by_category`).
- **Sum, Count, and grouping:**
  - `Count('id', filter=Q(...))` counts only rows matching a condition (such as low-stock products where `quantity_on_hand <= reorder_level`).
  - `Sum(ExpressionWrapper(F('quantity') * F('unit_price'), output_field=...))` computes line revenue inside SQL using historical price snapshots.
  - `Coalesce(..., Decimal('0.00'))` guarantees empty tables return `0.00` instead of `None`.
  - `TruncDate('sale__created_at')` groups sale items by calendar date for daily chart trends.
- **Data visualization & React chart integration:** Transforming API decimal strings into numeric values with `useMemo` and rendering responsive `BarChart` visualizations with `recharts` (`ResponsiveContainer`, `CartesianGrid`, `XAxis`, `YAxis`, `Tooltip`).
- **CSV generation & safety:** Streaming RFC-style CSV files with Python's `csv.writer`, `Content-Disposition: attachment`, and sanitizing values that start with `=`, `+`, `-`, `@`, `\t`, or `\r` to prevent spreadsheet formula injection.

## 3. Work Completed

### Backend (`analytics` app)

- Implemented [`backend/analytics/services.py`](../../../backend/analytics/services.py), [`serializers.py`](../../../backend/analytics/serializers.py), [`views.py`](../../../backend/analytics/views.py), and [`urls.py`](../../../backend/analytics/urls.py), mounted under `/api/businesses/<business_id>/analytics/` in [`backend/backend/urls.py`](../../../backend/backend/urls.py).
- All analytics and export endpoints enforce [`IsBusinessAdmin`](../../../backend/accounts/permissions.py) and scope every query to the authorized `business_id`:
  - `GET /api/businesses/<business_id>/analytics/dashboard/` (optional `?start_date=&end_date=`)
  - `GET /api/businesses/<business_id>/analytics/inventory-report/` and `.../export/` (optional `?low_stock_only=true|false`)
  - `GET /api/businesses/<business_id>/analytics/sales-report/` and `.../export/` (optional `?start_date=&end_date=`)
- Added five focused tests in [`backend/analytics/tests.py`](../../../backend/analytics/tests.py) verifying aggregation accuracy, historical `unit_price` preservation, date validation, Admin-only access (`403` for Staff/outsiders/anonymous), low-stock filtering, and CSV formula-injection escaping.

### Frontend (`DashboardPage`, `ReportsPage`, `Recharts`)

- Installed `recharts` (`^3.11.3`) in [`frontend/package.json`](../../../frontend/package.json).
- Added `downloadApiFile` in [`api.js`](../../../frontend/src/services/api.js) and [`frontend/src/services/analytics.js`](../../../frontend/src/services/analytics.js) (+ unit test [`analytics.test.js`](../../../frontend/src/services/analytics.test.js)).
- Updated [`DashboardPage.jsx`](../../../frontend/src/pages/DashboardPage.jsx):
  - **Admin:** Date-range filters (`All time`, `Last 7 days`, `Last 30 days`, custom range), 4 KPI cards (`Total products`, `Total stock value (cost)`, `Sales revenue`, `Low-stock products`), 2 Recharts bar charts (`Sales revenue by date` and `Stock value by category (cost)`), plus `Top-selling products` and `Low-stock watchlist` tables.
  - **Staff:** Non-metric Staff workspace overview with quick links to sales, purchases, and products (without calling Admin-only endpoints).
- Added [`ReportsPage.jsx`](../../../frontend/src/pages/ReportsPage.jsx) at `/reports` (Admin-only sidebar link in [`DashboardLayout.jsx`](../../../frontend/src/layouts/DashboardLayout.jsx)) with Inventory and Sales report tabs, filters, and **Export CSV** actions.

## 4. How the Dashboard Gets Its Numbers from Database Queries

```mermaid
flowchart LR
    Admin[Admin browser] -->|GET /analytics/dashboard/| View[DashboardAnalyticsView]
    View -->|IsBusinessAdmin| Perm[Verify Admin membership]
    Perm --> Query1[Product ORM aggregate & category group]
    Perm --> Query2[SaleItem ORM aggregate, top 5, & TruncDate]
    Query1 --> PG[(PostgreSQL)]
    Query2 --> PG
    PG -->|Decimal totals & grouped rows| View
    View -->|JSON summary| Admin
```

1. **Product & valuation metrics (`Product` table, active records only):**
   - `total_products` counts active products (`is_archived=False`) for `business_id`.
   - `total_stock_value` multiplies `quantity_on_hand * cost_price` per active product and sums the result in PostgreSQL (`ExpressionWrapper` + `Sum` + `Coalesce`), preserving decimal precision.
   - `low_stock_count` uses a conditional `Count('id', filter=Q(quantity_on_hand__lte=F('reorder_level')))` and `low_stock_products` fetches the lowest 10 active items.
   - `stock_by_category` groups active products by `(category_id, category__name)` and sums their cost valuation.
2. **Sales metrics (`Sale` and `SaleItem` tables):**
   - Optional `start_date` / `end_date` parameters filter `SaleItem` by `sale__created_at__date`.
   - `total_sales_revenue` sums `quantity * unit_price` directly from `SaleItem` (so later edits to `Product.selling_price` never rewrite historical revenue).
   - `top_selling_products` groups `SaleItem` rows by product, annotates `Sum('quantity')` and `Sum(quantity * unit_price)`, and orders descending to take the top 5.
   - `sales_by_date` truncates `sale__created_at` to a calendar date (`TruncDate`) and annotates daily revenue and distinct sale count.

## 5. Verification

- Backend full test suite (`manage.py test --verbosity 2` against PostgreSQL): **107 tests passed** (including 5 new tests in `analytics.tests` and PostgreSQL `ConcurrentSaleTests`).
- Django checks (`manage.py check --database default` and `manage.py makemigrations --check --dry-run`): passed with no issues and no pending migrations.
- OpenAPI schema validation (`manage.py spectacular --validate`): passed with 0 errors/warnings across 21 API paths.
- Frontend production build (`npm.cmd run build`), ESLint (`npm.cmd run lint`), and Node unit tests (`npm.cmd test`): passed (12 unit tests covering navigation, analytics/order/business-resource services, and product/order validation).
- Interactive browser clicking against running Django + Vite dev servers was not executed in this session (no local accounts were created).
