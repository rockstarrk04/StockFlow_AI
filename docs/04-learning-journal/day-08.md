# Day 8 — React Application Setup and Routing

## 1. Today's Objective

Start the StockFlow AI frontend in its own `frontend/` directory using React and Vite, and configure React Router for client-side navigation.

## 2. How React Renders Components

React components are JavaScript functions that return JSX, a syntax for describing the UI. React calls these functions to build a component tree, then updates the browser DOM to match that tree. When a component's state changes, React renders the affected component tree again and applies the necessary DOM updates.

## 3. Props and State

- **Props** are inputs passed from a parent component to a child. A component reads its props but should not change them.
- **State** is data a component owns and can update over time. Updating state asks React to render the component again with the new value.

For example, a reusable button could receive its label as a prop, while a form could keep its current input values in state.

## 4. Vite and React Router

Vite provides the development server and production build. React Router maps browser paths to React components without requiring a full page reload. Route definitions live in `src/app/`; `/` redirects to `/login`, and `/login`, `/register`, and `/dashboard` render the starter screens. Unknown paths show a not-found page.

The source folders separate route setup, pages, layouts, shared components, and API services. `services/api.js` centralizes JSON requests, includes browser cookies, supports an optional CSRF token, and preserves API validation errors. The Login page first requests a CSRF token and then posts credentials to establish a Django session. The Register page posts the owner account and business details to the registration endpoint.

## 5. Current Scope

Login and registration forms are connected to the existing Django endpoints and show loading, server validation, and error states. Successful registration returns to Login with a confirmation; it does not log the new user in. Successful login creates a session and navigates to Dashboard. The dashboard has a responsive header/sidebar shell and shows an empty state instead of fabricated metrics because no summary endpoint exists yet. Day 9 adds client-side session restoration through an auth context and a current-session endpoint; the dashboard route remains unprotected.

## 6. Run and Verify

From the `frontend/` directory in PowerShell:

```powershell
npm.cmd ci
npm.cmd run dev
npm.cmd run build
npm.cmd run lint
```

Open the URL printed by Vite. Confirm that `/` redirects to `/login`, the `/login`, `/register`, and `/dashboard` pages render, navigation links work, and an unknown path displays the not-found page. At `/dashboard`, check the desktop layout and mobile widths and make sure no horizontal overflow appears.

The production build and ESLint passed. Browser checks confirmed the dashboard empty state contains no business metrics and the page has no horizontal overflow at 375px and 320px viewport widths. `npm.cmd` avoids PowerShell's `npm.ps1` execution-policy restriction when present.

Login and Register were checked at desktop (1280px) and mobile (375px and 320px) widths. Each form card fit its viewport without horizontal overflow. The login and registration browser flows were checked with controlled API responses for registration field errors, successful registration notice, login failure, CSRF header submission, and successful-login navigation. A read-only `GET /api/accounts/login/` also returned a CSRF token and cookie through Vite's `/api` proxy. The 12 existing Django account registration/login tests passed; the browser checks did not create local accounts.
