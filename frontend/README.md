# StockFlow AI frontend

The frontend is a React application built with Vite. React Router handles client-side routes, and the source is organized by responsibility:

```text
src/
  app/         route definitions
  pages/       login, registration, and dashboard screens
  layouts/     shared authentication and dashboard shells
  components/  reusable form and navigation UI
  services/    shared API request helper
```

The root path redirects to `/login`. Login and registration submit to the existing Django account API. Login first requests a CSRF token, then creates a Django session; successful registration returns to the Login page because registration does not sign in automatically. `/dashboard` has a responsive header/sidebar shell and an empty state; it shows no business metrics because the backend summary API is not implemented. Unknown paths show a not-found page.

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

Login navigates to `/dashboard` after success. Session restoration and route protection are not implemented because the backend has no current-user endpoint; refreshing the page does not re-establish client-side auth state.

## Checks

```powershell
npm.cmd run build
npm.cmd run lint
```

On `/dashboard`, also check the sidebar and empty state at desktop and mobile widths. The dashboard should not show metrics until a backend summary API is available.

The Login and Register forms have been checked at 1280px, 375px, and 320px widths; each form card fits the viewport without horizontal overflow.
