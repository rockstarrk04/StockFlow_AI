# StockFlow AI Frontend

The frontend is a React 19 application built with Vite 8, React Router 7, and Recharts 3. Source code under `src/` is organized by responsibility:

```text
src/
  app/         route definitions (App.jsx), AuthContext/AuthProvider, ProtectedRoute
  pages/       auth, dashboard, catalog, contacts, orders, reports, forecast, and AI assistant screens
  layouts/     AuthLayout and DashboardLayout (business selector, role-filtered sidebar, sign out)
  components/  controlled FormField, StatusBanner, ConfirmDialog, PaginationControls,
               SimpleEntityManager, TransactionListView, TransactionDetailView,
               TransactionFormView, and Navigation
  services/    apiRequest/downloadApiFile, auth, businessResources, inventory, contacts,
               orders, analytics, and aiAssistant helpers
  utils/       client-side validation, scaled decimal helpers, and payload builders
```

## Implemented Routes

- `/` → redirects to `/login`
- `/login`, `/register` → public session login (CSRF-protected) and owner registration (redirects to `/login` on `201`)
- `/dashboard` → protected; renders Admin KPI cards, date-range filters, Recharts bar charts, top-selling products, and low-stock watchlist for Admins, or a non-metric quick-action workspace view for Staff
- `/products`, `/products/new`, `/products/:productId/edit` → product list (search, category filter, active/archived filter, pagination, read-only stock, Admin-only archive confirmation) and dedicated controlled create/edit pages
- `/categories`, `/suppliers`, `/customers` → search, active/archived filter, pagination, inline create/edit, and Admin-only archive confirmation
- `/purchases`, `/purchases/new`, `/purchases/:purchaseId` → purchase history, detail snapshot, and dynamic multi-item purchase creation
- `/sales`, `/sales/new`, `/sales/:saleId` → sales history, detail snapshot, and dynamic multi-item sale creation with available stock display and duplicate-row oversell checks
- `/reports` → Admin-only Inventory and Sales reports with filters and CSV downloads
- `/forecast` → Admin-only moving-average demand forecast with lookback/horizon controls, risk filters, Recharts stock-vs-demand chart, and reorder recommendations
- `/assistant` → read-only AI Business Assistant chat (quick prompts, role-aware mode selector, grounded context summary chips)
- `*` → not-found screen

## Session, CSRF, and Role Behavior

- `AuthProvider` calls `GET /api/accounts/me/` on startup to restore user details, ordered business memberships, and `csrfToken` in memory (nothing is written to `localStorage`).
- `ProtectedRoute` waits for session verification and redirects signed-out visitors to `/login`.
- Every `POST`, `PATCH`, and `DELETE` request includes `credentials: 'include'` and the `X-CSRFToken` header.
- When a user belongs to multiple businesses, `DashboardLayout` provides a business selector and keys `<Outlet key={activeBusinessId ?? 'no-business'} />` so active screen state resets cleanly on switch. Selected business defaults to the first membership after a page refresh.
- Sidebar navigation filters Admin-only links (`Reports`, `Forecast`) based on the active membership role. Backend permission classes (`IsBusinessMember`, `IsBusinessAdmin`) remain authoritative for all data and mutations.

## Run Locally

Install dependencies and start Vite:

```powershell
npm.cmd ci
npm.cmd run dev
```

Start Django in another terminal from `backend/`:

```powershell
..\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Vite proxies `/api` requests to `http://127.0.0.1:8000` (configured in `vite.config.js`). `api.js` reads `VITE_API_BASE_URL` and defaults to `/api`.

## Checks

```powershell
npm.cmd run build
npm.cmd run lint
npm.cmd test
```

`npm.cmd test` executes **13** Node unit tests (`node --test`) covering role-based navigation filtering (`navigation.test.js`), business-resource/order/analytics/AI-assistant guard and query helpers (`businessResources.test.js`, `orders.test.js`, `analytics.test.js`, `aiAssistant.test.js`), and client-side validation/decimal payload builders (`validation.test.js`).
