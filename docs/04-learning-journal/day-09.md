# Day 9 — Frontend Authentication Flow

## 1. Today's Objective

Explain how a browser login travels through React and the API to Django, how Django sessions and CSRF protection work together, and how React restores or ends a session.

## 2. Why This Project Uses Sessions

The backend uses Django session authentication, not JWT. After a successful login, Django creates a session and sends a session cookie. The browser stores and sends that cookie on later API requests; React does not copy it into JavaScript storage or refresh an access token.

A CSRF token has a different job: it helps Django reject unsafe requests, such as login or logout POSTs, that did not come from a page able to obtain the site's CSRF token. The frontend sends the token in the `X-CSRFToken` header, while the browser sends the cookie. The CSRF token does not identify the user or replace the session cookie.

## 3. Current-Session Endpoint

`GET /api/accounts/me/` requires an authenticated Django session. It returns safe user fields, the user's business memberships in business-ID order, and a current CSRF token. Passwords and authentication credentials are not returned. An unauthenticated or expired session is rejected; the React provider treats this as a signed-out state.

The login and current-session views share the same response-building helper, so the frontend receives a consistent session shape. This endpoint does not change the database and requires no migration.

## 4. React Auth Context

`AuthProvider` wraps the application and exposes the current user, memberships, CSRF token, startup loading state, session-verification error state, and a `signIn` function through `useAuth()`.

At startup the provider requests the current session. A successful response restores the signed-in user and memberships in memory. An unauthenticated response becomes a signed-out state; network and server failures remain a separate visible verification error. When login succeeds, the provider immediately stores that response, so the UI does not need to wait for another session request.

React state is temporary and is not written to local storage. After refresh, the browser sends its session cookie again and the current-session endpoint rebuilds the state.

## 5. End-to-End Flow

### Login

```mermaid
sequenceDiagram
    actor User
    participant React as React app
    participant Browser
    participant Vite as Vite dev proxy
    participant Django as Django REST API

    User->>React: Submit username and password
    React->>Browser: Request GET /api/accounts/login/
    Browser->>Vite: GET /api/accounts/login/
    Vite->>Django: Forward /api request
    Django-->>Vite: CSRF token and CSRF cookie
    Vite-->>Browser: Forward response and cookies
    Browser-->>React: Return CSRF token JSON
    React->>Browser: POST credentials with X-CSRFToken
    Browser->>Vite: Send POST and applicable cookies
    Vite->>Django: Forward POST
    Django->>Django: Validate CSRF and credentials; create session
    Django-->>Vite: User, memberships, CSRF token, session cookie
    Vite-->>Browser: Forward response and cookies
    Browser-->>React: Return login response
    React->>React: Store auth state in AuthProvider
    React-->>User: Navigate to Dashboard
```

In development, the browser requests a same-origin `/api/...` URL from Vite. The proxy in `vite.config.js` forwards that request to Django at `http://127.0.0.1:8000`; the browser still handles the response cookies for the Vite origin.

The Login page calls `signIn()` in the auth context. The auth service first sends `GET /api/accounts/login/` to obtain a CSRF token and cookie. It then posts the username and password with that token in `X-CSRFToken`. The shared API helper uses `credentials: 'include'`, so the browser sends cookies with requests. Django's CSRF protection checks the unsafe login POST, Django authenticates the credentials, and `login()` establishes the session. The response includes safe user and membership details plus a refreshed CSRF token. The browser stores the session cookie; the provider stores the response data in memory.

### Refresh and protected route

When the page reloads, the React provider starts in a loading state and requests `GET /api/accounts/me/`. The browser automatically sends the session cookie. Django REST Framework's `SessionAuthentication` validates it and returns the current user, memberships, and CSRF token. The provider restores the in-memory state, then `ProtectedRoute` renders `/dashboard`. If the session is missing, invalidated, or expired, Django rejects the request and the user is redirected to Login. Network/server failures are shown as verification errors rather than being described as a valid session.

### Logout and registration

The Sign out button calls the auth service with the CSRF token held in the context. The browser sends the session cookie and `X-CSRFToken` on `POST /api/accounts/logout/`. Django's authenticated logout endpoint clears the current session and returns `204 No Content`; only then does React clear its auth context and navigate to Login. If logout fails, the UI shows an error and does not claim that the session ended.

Registration is a separate public POST. It creates a user, business, and initial Admin membership, but does not create a login session; the user must sign in afterward.

## 6. Scope and Remaining Work

The protected `/dashboard` route waits for session restoration and redirects visitors without an authenticated user to Login. The dashboard Sign out button uses the existing CSRF-protected Django logout endpoint; successful logout clears the React auth context and returns to Login, while a failed request is shown without clearing state. When a user has multiple business memberships, a selector chooses the active business and the navigation component filters items using that membership's role. The selection defaults to the first membership after refresh. Overview is currently shared by Admin and Staff; role-specific links await their frontend pages. This project uses Django sessions, not JWT. Backend permissions remain the authority for access to business data, while client auth state controls frontend behavior.

## 7. Verification

All 22 account tests passed, including anonymous, expired, and invalidated-session cases. The frontend production build, ESLint, and three Node navigation tests passed. Browser checks with controlled API responses verified signed-out dashboard redirection, Admin/Staff membership selection with shared Overview navigation, logout's CSRF header, and redirection after invalidation/logout. No local account records were created.
