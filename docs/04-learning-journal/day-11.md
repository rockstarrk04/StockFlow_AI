# Day 11 — Purchase and Sales UI

## 1. Today's Objective

Implement purchase and sales listing, detail, and dynamic multi-item creation pages, display available stock on transaction forms, prevent invalid quantities in the UI, and connect everything to Django REST Framework and PostgreSQL.

## 2. Concepts to Learn

- **Dynamic React forms:** Adding and removing line-item rows at runtime while keeping each row controlled (`product`, `quantity`, and `unit_cost` or `unit_price`) with stable row IDs as React `key`s.
- **Array state management:** Updating, appending, and removing items immutably with `.map()` and `.filter()` so React detects changes and keeps row-level error messages aligned.
- **API request lifecycle:** Managing initial catalog/contact loading, in-flight submission (`isSubmitting`), success navigation with feedback banners, and `400` validation recovery (including refreshing available product stock after an insufficient-stock error).
- **Client-side vs. server-side validation:** Using client validation for immediate UX feedback (non-empty items, positive quantities, explicit nonnegative unit prices, and duplicate-row sale stock totals) while relying on the backend for security and concurrency integrity.
- **Business workflow design:** Keeping historical purchases and sales immutable in the MVP (`GET` list/detail + `POST` create, with no edit or delete), leaving `unit_cost` and `unit_price` blank by default so operators explicitly confirm actual transaction prices, and reflecting updated `quantity_on_hand` after completion.

## 3. Work Completed

### Backend transaction listing & detail (`FR-19`)

- Extended [`PurchaseViewSet`](../../../backend/orders/views.py) and [`SaleViewSet`](../../../backend/orders/views.py) from create-only to list, retrieve, and create (`GET` list, `GET` detail, `POST` create), keeping `PUT`/`PATCH`/`DELETE` disallowed (`405 Method Not Allowed`).
- Added [`PurchaseReadSerializer`](../../../backend/orders/serializers.py) and [`SaleReadSerializer`](../../../backend/orders/serializers.py) (alongside `PurchaseItemReadSerializer`, `SaleItemReadSerializer`, and `TransactionReadTotalsMixin`) returning `supplier_name`/`customer_name`, `item_count`, `total_amount`, `product_name`, `product_sku`, and `line_total`, using `select_related`, `prefetch_related`, search filtering, and `InventoryPagination`.
- Kept `Purchase` and `Sale` models unchanged (no database migration needed).
- Added four focused tests in [`OrderReadAPITests`](../../../backend/orders/tests.py) and expanded [`orders/test_api_docs.py`](../../../backend/orders/test_api_docs.py).

### Frontend orders UI, services, and validation

- Added [`frontend/src/services/orders.js`](../../../frontend/src/services/orders.js) (`purchasesApi` and `salesApi` with `list`, `retrieve`, and CSRF-protected `create`) and generalized [`listAllActiveRecords`](../../../frontend/src/services/businessResources.js) for products, categories, suppliers, and customers.
- Added dynamic line-item validation (`validateOrderForm`), scaled integer decimal helpers (`toScaledInt`, `formatThousandths`), payload builders (`buildOrderPayload`), and exact preview totals (`computeOrderPreviewTotal`) in [`frontend/src/utils/validation.js`](../../../frontend/src/utils/validation.js).
- Built reusable [`TransactionListView.jsx`](../../../frontend/src/components/TransactionListView.jsx), [`TransactionDetailView.jsx`](../../../frontend/src/components/TransactionDetailView.jsx), and [`TransactionFormView.jsx`](../../../frontend/src/components/TransactionFormView.jsx), wired to:
  - `/purchases`, `/purchases/new`, `/purchases/:purchaseId`
  - `/sales`, `/sales/new`, `/sales/:saleId`
- Updated [`DashboardLayout.jsx`](../../../frontend/src/layouts/DashboardLayout.jsx), [`app/App.jsx`](../../../frontend/src/app/App.jsx), and [`index.css`](../../../frontend/src/index.css).

## 4. Why Backend Validation Is Mandatory Even When Frontend Validation Exists

1. **The browser is untrusted:** Any user or script can bypass React entirely using `curl`, Postman, or browser DevTools and send negative quantities, negative prices, archived products, or cross-business product IDs directly to `POST /api/businesses/<id>/sales/`.
2. **Browser state can be stale:** React checks `quantity_on_hand` using the product list loaded when the form opened. If another staff member sells units seconds later, the browser still thinks stock is available.
3. **Concurrency requires database locks:** Two simultaneous sales for the last unit can both pass frontend validation in two separate browsers. Only Django's `transaction.atomic()` + PostgreSQL `select_for_update()` row locking (ordered by product ID) serializes the stock check and guarantees inventory never drops below zero.
4. **Immutable audit integrity:** Backend serializers and services enforce business scoping (`IsBusinessMember`), active-record rules, and atomic `StockMovement` ledger entries regardless of which client sends the request.

## 5. Verification

- Backend full test suite (`manage.py test --verbosity 2` against PostgreSQL): **102 tests passed** (including 4 new tests in `OrderReadAPITests`, `orders.test_api_docs`, and `ConcurrentSaleTests`).
- Django checks (`manage.py check --database default` and `manage.py makemigrations --check --dry-run`): passed with no issues and no pending migrations.
- OpenAPI schema validation (`manage.py spectacular --validate`): passed with 0 errors/warnings across 16 API paths.
- Frontend production build (`npm.cmd run build`), ESLint (`npm.cmd run lint`), and Node unit tests (`npm.cmd test`): passed (11 unit tests covering navigation, business-resource/order services, and product/order validation).
- Interactive browser clicking against running Django + Vite dev servers was not executed in this session (no local accounts were created).
