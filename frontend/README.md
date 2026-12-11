# StockFlow AI frontend

The frontend is a React application built with Vite. React Router handles client-side routes, and the source is organized by responsibility:

```text
src/
  app/         route definitions and shared authentication state
  pages/       login, registration, dashboard, inventory, contact, order, report, forecast, and AI assistant screens
  layouts/     shared authentication and dashboard shells
  components/  reusable form, dialog, pagination, transaction, and navigation UI
  services/    shared API request, auth, inventory, contact, order, analytics, and AI assistant helpers
  utils/       client-side form validation and payload builders
```

The root path redirects to `/login`. Login and registration submit to the existing Django account API. Login first requests a CSRF token, then creates a Django session; successful registration returns to the Login page because registration does not sign in automatically. `/dashboard` renders Admin KPIs, Recharts visualizations, and top-selling/low-stock tables for Admins, or a non-metric quick-action overview for Staff. Protected workspace routes also include `/products`, `/products/new`, `/products/:productId/edit`, `/categories`, `/suppliers`, `/customers`, `/purchases`, `/purchases/new`, `/purchases/:purchaseId`, `/sales`, `/sales/new`, `/sales/:saleId`, Admin-only `/reports` (Inventory & Sales reports with CSV export), Admin-only `/forecast` (moving-average demand forecast, stock-vs-demand Recharts chart, and reorder recommendations), and `/assistant` (read-only AI Business Assistant chat scoped by business and role), connected to the business-scoped Django endpoints with controlled/dynamic forms, search/filtering, pagination, read-only stock display, and Admin-only archive confirmation on catalog/contact records. When a user has multiple memberships, the dashboard lets them select the active business; navigation items are filtered using that membership's role and workspace state resets for the selected business. The selected business resets to the first membership after a refresh. Unknown paths show a not-found page.

## Requirements

Install a supported Node.js version and npm.

## Run locally

From this directory, install the locked dependencies and start Vite:

```powershell
npm.cmd ci
npm.cmd run dev
```

Open the local URL printed by Vite. In PowerShell, use `npm.cmd` if script execution policy blocks `npm.ps1`.

For the login and registration forms, also start Django from another terminal at `http://127.0.0.1:8000`:

```powershell
Set-Location backend
..\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Vite proxies `/api` to that local Django server, keeping requests same-origin during development. The API helper reads `VITE_API_BASE_URL` and defaults to `/api`. Configure CORS, cookies, and CSRF trusted origins appropriately for production.

The `AuthProvider` loads the current Django session through `GET /api/accounts/me/` when the app starts and exposes the user, memberships, CSRF token, and loading/error state through `useAuth()`. Successful login updates that state immediately. The browser manages the Django session cookie; React keeps only in-memory state and restores it from the API after a refresh. The protected dashboard waits for this check and redirects signed-out visitors to Login. Its Sign out button sends the current CSRF token to Django; a successful response clears the context and returns to Login, while a failed request shows an error and keeps the current state.

Role-based visibility is a frontend convenience only. Django session authentication and backend permission classes remain authoritative for data access.

## Checks

```powershell
npm.cmd run build
npm.cmd run lint
npm.cmd test
```

`npm.cmd test` runs the Node unit tests covering role-based navigation filtering, business-resource/order/analytics/AI-assistant query and guard helpers, and client-side product/order validation and payload helpers. On `/dashboard`, `/reports`, `/forecast`, `/assistant`, and the inventory/contact/order pages, also check the sidebar, charts, tables, and forms at desktop and mobile widths.

The Login and Register forms have been checked at 1280px, 375px, and 320px widths; each form card fits the viewport without horizontal overflow.
