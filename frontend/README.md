# StockFlow AI frontend

The frontend is a React application built with Vite. React Router handles client-side routes, and the source is organized by responsibility:

```text
src/
  app/         route definitions and shared authentication state
  pages/       login, registration, and dashboard screens
  layouts/     shared authentication and dashboard shells
  components/  reusable form and navigation UI
  services/    shared API request and account helpers
```

The root path redirects to `/login`. Login and registration submit to the existing Django account API. Login first requests a CSRF token, then creates a Django session; successful registration returns to the Login page because registration does not sign in automatically. `/dashboard` has a responsive header/sidebar shell and an empty state; it shows no business metrics because the backend summary API is not implemented. The dashboard is protected and redirects signed-out visitors to Login. When a user has multiple memberships, the dashboard lets them select the active business; navigation items are filtered using that membership's role. Currently only the shared Overview destination exists, so role-specific links are deferred until their frontend pages are implemented. The selected business resets to the first membership after a refresh. Unknown paths show a not-found page.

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

`npm.cmd test` checks that shared and role-restricted navigation entries are filtered correctly for Admin and Staff. On `/dashboard`, also check the sidebar and empty state at desktop and mobile widths. The dashboard should not show metrics until a backend summary API is available.

The Login and Register forms have been checked at 1280px, 375px, and 320px widths; each form card fits the viewport without horizontal overflow.
