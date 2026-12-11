# Day 10 — Inventory, Supplier, and Customer UI

## 1. Today's Objective

Build the React user interface for managing products, categories, suppliers, and customers, connect all screens to the business-scoped Django REST API, and add loading, success, validation, and error states.

## 2. Concepts to Learn

- **Controlled components:** Input, select, and textarea elements whose displayed value comes from React `state` (`value={...}`) and whose changes call `setState` via `onChange`. React stays the single source of truth for form inputs, making validation, clearing, and editing predictable.
- **React forms:** Managing form submission with `onSubmit` and `event.preventDefault()`, disabling submit buttons while a request is in flight, and mapping both client-side and server-side validation errors back to individual fields.
- **API state management:** Tracking loading, data, error, filter, search, and pagination states for asynchronous requests, canceling stale in-flight fetches with `AbortController`, and resetting page/filter state when switching the active business.
- **Form validation:** Running quick client-side checks (required fields, maximum lengths, nonnegative prices/reorder levels, decimal precision) for immediate feedback while relying on Django serializers and PostgreSQL constraints as the real authority.
- **Reusable components:** Sharing UI structure (`FormField`, `StatusBanner`, `ConfirmDialog`, `PaginationControls`, and `SimpleEntityManager`) and API client factories (`createBusinessResourceClient`) across Categories, Suppliers, and Customers instead of duplicating code.
- **Error handling:** Distinguishing network/server failures from field-level `400` validation responses (`getApiFieldError` and `getApiErrorMessage`) so users can fix specific fields without losing their form input.

## 3. Work Completed

### Backend validation alignment

- Hardened [`ProductSerializer`](../../../backend/inventory/serializers.py) so client mistakes return clean `400 Bad Request` field errors instead of database `IntegrityError` responses:
  - Enforced `min_value=0.000` on `reorder_level`.
  - Validated `(business, sku)` uniqueness per business (allowing the same SKU when updating the existing product or in a different business).
  - Rejected assigning an archived category when creating or changing a product's category, while still permitting unrelated edits on products whose existing category was archived earlier.
  - Added a `Mapping` type check in `BusinessScopedModelSerializer.to_internal_value` for non-object JSON payloads.
- Added focused tests in [`backend/inventory/tests.py`](../../../backend/inventory/tests.py) covering all four cases.

### Frontend services, components, and pages

- **API services:** Added [`frontend/src/services/businessResources.js`](../../../frontend/src/services/businessResources.js), [`inventory.js`](../../../frontend/src/services/inventory.js), and [`contacts.js`](../../../frontend/src/services/contacts.js) using `apiRequest`, query-string serialization, and required `csrfToken` checks on `POST`, `PATCH`, and `DELETE`. Added `getApiErrorMessage` in [`api.js`](../../../frontend/src/services/api.js).
- **Reusable UI and validation:**
  - Extended [`FormField.jsx`](../../../frontend/src/components/FormField.jsx) to support controlled `<input>`, `<select>`, and `<textarea>` elements alongside uncontrolled auth fields.
  - Added [`StatusBanner.jsx`](../../../frontend/src/components/StatusBanner.jsx), [`ConfirmDialog.jsx`](../../../frontend/src/components/ConfirmDialog.jsx), [`PaginationControls.jsx`](../../../frontend/src/components/PaginationControls.jsx), [`SimpleEntityManager.jsx`](../../../frontend/src/components/SimpleEntityManager.jsx), and [`validation.js`](../../../frontend/src/utils/validation.js).
- **Screens and routing:**
  - Added [`ProductsPage.jsx`](../../../frontend/src/pages/ProductsPage.jsx) with search (name, SKU, description, category name), category filter, active/archived status filter, pagination, read-only `quantity_on_hand` and low-stock indicator, and Admin-only archive confirmation.
  - Added [`ProductFormPage.jsx`](../../../frontend/src/pages/ProductFormPage.jsx) at `/products/new` and `/products/:productId/edit` for controlled product creation and editing, keeping `quantity_on_hand` read-only.
  - Added [`CategoriesPage.jsx`](../../../frontend/src/pages/CategoriesPage.jsx), [`SuppliersPage.jsx`](../../../frontend/src/pages/SuppliersPage.jsx), and [`CustomersPage.jsx`](../../../frontend/src/pages/CustomersPage.jsx).
  - Updated [`DashboardLayout.jsx`](../../../frontend/src/layouts/DashboardLayout.jsx) navigation links (`Overview`, `Products`, `Categories`, `Suppliers`, `Customers`) and keyed `<Outlet>` by `activeBusinessId` so switching businesses resets page state cleanly.

## 4. How Form Data Moves from React to Django and PostgreSQL

```mermaid
sequenceDiagram
    actor User
    participant Form as React controlled form
    participant Service as Frontend API service
    participant Vite as Vite proxy /api
    participant DRF as Django ViewSet & Serializer
    participant DB as PostgreSQL

    User->>Form: Type values (controlled state) and submit
    Form->>Form: Run client-side validation
    Form->>Service: Call create/update with payload and csrfToken
    Service->>Vite: POST or PATCH JSON + session cookie + X-CSRFToken
    Vite->>DRF: Forward request to /api/businesses/{id}/...
    DRF->>DRF: Authenticate session, validate CSRF, check IsBusinessMember
    DRF->>DRF: Validate fields, business context, SKU uniqueness, active category
    DRF->>DB: Execute parameterized INSERT or UPDATE
    DB-->>DRF: Return committed row (or constraint result)
    DRF-->>Vite: 201 Created / 200 OK JSON (or 400 field errors)
    Vite-->>Service: Forward JSON response
    Service-->>Form: Resolve saved record (or throw ApiError)
    Form-->>User: Navigate / refresh list with success banner (or show field errors)
```

1. **React state & validation:** As the user types into a `FormField`, `onChange` updates the React state object (`values`), which immediately updates the input's `value` prop. On submit, `event.preventDefault()` stops a browser reload and `validateProductForm` / `validateSimpleName` catches obvious formatting or required-field errors before a network call.
2. **HTTP request with session & CSRF:** The page calls `productsApi.create(...)` or `productsApi.update(...)`, which delegates to `apiRequest`. The browser automatically includes the Django `sessionid` and `csrftoken` cookies (`credentials: 'include'`), and `apiRequest` attaches `Content-Type: application/json` and the `X-CSRFToken` header.
3. **Django authentication, permissions, and serializer:** `CsrfViewMiddleware` verifies the CSRF token, DRF `SessionAuthentication` loads the signed-in user, and `IsBusinessMember` checks that the user belongs to the `business_id` in the URL. The ViewSet passes that trusted `Business` into the serializer context; the serializer rejects unexpected/read-only fields (such as `business` or `quantity_on_hand`), checks business ownership and uniqueness, and calls `save()`.
4. **PostgreSQL persistence:** Django's ORM executes a parameterized `INSERT` or `UPDATE` against PostgreSQL. Database constraints (such as `(business_id, sku)` uniqueness and nonnegative stock/reorder checks) act as a final safety net.
5. **Response & UI feedback:** On `200`/`201`, React updates state or navigates back to `/products` with a success `StatusBanner`. On `400`, `ApiError` carries the JSON error map so `getApiFieldError` highlights the exact field without clearing what the user typed.

## 5. MVP Rules Preserved

- **Soft archive instead of hard delete:** `DELETE` archives records (`is_archived = true`) and is available only to **Admin** members (`IsBusinessAdmin`); Staff members see `Edit` without `Archive`, and the backend continues to reject unauthorized `DELETE` requests with `403`.
- **Read-only stock balance:** `quantity_on_hand` is displayed in the product table and edit screen as read-only and is never sent in create/update payloads.

## 6. Verification

- Backend full test suite (`manage.py test --verbosity 2` against PostgreSQL): **98 tests passed** (including 4 new tests in `inventory.tests` for negative `reorder_level`, duplicate SKU rejection, archived category assignment, and non-object JSON payloads, plus the PostgreSQL `ConcurrentSaleTests`).
- Django checks (`manage.py check --database default` and `manage.py makemigrations --check --dry-run`): passed with no issues and no pending migrations.
- Frontend production build (`npm.cmd run build`): passed (51 modules transformed).
- Frontend ESLint (`npm.cmd run lint`): passed with 0 errors and 0 warnings.
- Frontend unit tests (`npm.cmd test`): **8 tests passed** (3 navigation tests, 3 validation/payload tests, and 2 business-resource service tests).
- Interactive browser clicking against a running dev server was not executed in this session (no local accounts were created).
