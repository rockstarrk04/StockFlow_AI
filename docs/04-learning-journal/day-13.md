# Day 13 — AI Demand Forecasting

## 1. Today's Objective

Implement read-only moving-average demand forecasting (`FR-22`) from historical sales, compare estimated demand against current stock and reorder levels, identify stockout risk, calculate recommended reorder quantities, and display the forecast in a dedicated React view.

## 2. Concepts to Learn

- **Time-series data basics:** Ordering historical `SaleItem` quantities by calendar date within a fixed lookback window (`[today - (lookback_days - 1), today]`) so zero-sale days count toward the daily rate.
- **Moving averages:** Computing a Simple Moving Average (SMA) daily demand rate over the recent lookback window and scaling it across the forecast horizon.
- **Forecasting limitations:** Understanding when simple historical averages fail (seasonality, sudden promotions, stockouts during the lookback window, new products with little history, and supplier lead-time spikes).
- **Business rules:** Keeping forecasting strictly **advisory** (`NFR-06`) — it reads sales and product stock, never writes to `Product.quantity_on_hand` or `StockMovement`, and enforces `IsBusinessAdmin` + business isolation.
- **Backend service separation:** Isolating query and math logic inside [`backend/analytics/forecasting.py`](../../../backend/analytics/forecasting.py) so views handle HTTP parsing/permissions while pure functions (`calculate_product_forecast`) can be unit-tested independently with exact sample numbers.
- **API response design:** Returning clear units, window boundaries (`window_start`, `window_end`), `advisory_only: true`, `method: "simple_moving_average"`, summary totals, and per-product risk classifications (`high`, `medium`, `low`).

## 3. Why Moving Averages, How the Calculation Works, and When It May Be Inaccurate

### Why Simple Moving Averages (SMA)?

For small businesses, a moving average is transparent, deterministic, fast to compute inside Django/PostgreSQL without external ML infrastructure, and works even when a product has only a few weeks of sales history. Operators can easily verify every number on screen with basic arithmetic.

### How the Calculation Works

1. **Historical sales query:** `get_historical_sales_by_product` sums `SaleItem.quantity` per active product for `sale__business_id` over the last `lookback_days` (default `30` days).
2. **Average daily demand:**
   $$\text{avg\_daily\_demand} = \frac{\text{sold\_in\_window}}{\text{lookback\_days}}$$
   Dividing by all calendar days in the window (not just days with a sale) prevents intermittent sellers from looking like daily best-sellers.
3. **Estimated demand:**
   $$\text{estimated\_demand} = \frac{\text{sold\_in\_window} \times \text{forecast\_days}}{\text{lookback\_days}}$$
   (Computed before rounding to 3 decimal places to avoid intermediate rounding drift.)
4. **Stockout risk & days remaining:**
   - `days_of_stock_left = current_stock / avg_daily_demand` (or `null` when `avg_daily_demand == 0`).
   - **High risk:** `estimated_demand > current_stock` (projected to run out within the forecast horizon) or `current_stock == 0` with positive demand.
   - **Medium risk:** Current stock covers `estimated_demand`, but `current_stock <= reorder_level` or `current_stock - estimated_demand <= reorder_level`.
   - **Low risk:** Remaining stock stays above `reorder_level`.
5. **Recommended reorder quantity:**
   $$\text{recommended\_reorder\_qty} = \max\bigl(0,\ (\text{estimated\_demand} + \text{reorder\_level}) - \text{current\_stock}\bigr)$$
   This recommends ordering enough units to cover projected demand over `forecast_days` plus maintain the product's `reorder_level` safety buffer.

### When the Forecast May Be Inaccurate

- **Seasonal or holiday spikes:** A flat 30-day average lags behind sudden seasonal surges or drops.
- **Historical stockouts (censored demand):** If a product was out of stock for 10 of the last 30 days, past sales recorded `0` on those days even though customers wanted to buy it — causing the forecast to underestimate true demand.
- **Brand-new products or one-off bulk orders:** Too little history or a single unusual wholesale order skews the average.
- **Price changes, promotions, or supplier lead times:** Moving averages look only at past quantities and do not know about upcoming discounts or long shipping times.

## 4. Work Completed

- **Backend:** Added [`backend/analytics/forecasting.py`](../../../backend/analytics/forecasting.py), `DemandForecastSerializer` / `DemandForecastItemSerializer` in [`serializers.py`](../../../backend/analytics/serializers.py), `DemandForecastView` (`GET /api/businesses/<business_id>/analytics/forecast/`) in [`views.py`](../../../backend/analytics/views.py) and [`urls.py`](../../../backend/analytics/urls.py), plus `DemandForecastTests` and `DemandForecastAPITests` in [`backend/analytics/tests.py`](../../../backend/analytics/tests.py).
- **Frontend:** Added `getDemandForecast` in [`analytics.js`](../../../frontend/src/services/analytics.js) (+ guard test in [`analytics.test.js`](../../../frontend/src/services/analytics.test.js)), built [`ForecastPage.jsx`](../../../frontend/src/pages/ForecastPage.jsx) (`/forecast`, Admin-only sidebar link in [`DashboardLayout.jsx`](../../../frontend/src/layouts/DashboardLayout.jsx)) with history/horizon selectors, risk filter, KPI cards, Recharts stock-vs-demand bar chart, and reorder recommendations table.

## 5. Verification

- Backend full test suite (`manage.py test --verbosity 2` against PostgreSQL): **110 tests passed** (including `DemandForecastTests`, `DemandForecastAPITests`, and PostgreSQL `ConcurrentSaleTests`).
- Django checks (`manage.py check --database default` and `manage.py makemigrations --check --dry-run`): passed with no issues and no pending migrations.
- OpenAPI schema validation (`manage.py spectacular --validate`): passed with 0 errors/warnings across 22 API paths.
- Frontend production build (`npm.cmd run build`), ESLint (`npm.cmd run lint`), and Node unit tests (`npm.cmd test`): passed (12 unit tests covering navigation, analytics/forecast/order/business-resource services, and product/order validation).
- Interactive browser clicking against running Django + Vite dev servers was not executed in this session (no local accounts were created).
