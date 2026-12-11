# System Architecture

## Architecture style

StockFlow AI will start as a **modular monolith**. The backend is one Django deployment with modules grouped by business responsibility. This keeps local development and deployment manageable while preserving clear boundaries that can be tested independently.

## High-level components

```mermaid
flowchart LR
    user[Business user] --> browser[Web browser]
    browser --> react[React frontend]
    react -->|HTTPS JSON request| api

    subgraph backend["Django REST Framework modular monolith"]
        api[API endpoints] --> auth[Authentication and business membership/role checks]
        auth --> validation[Serializer and request validation]
        validation --> services[Business services]
        services --> modules[Accounts, inventory, transactions, analytics]
        modules --> orm[Django ORM]
    end

    orm -->|Queries and updates| db[(PostgreSQL)]
    db -->|Results| orm
    orm --> modules
    modules --> services
    services --> api
    api -->|JSON response| react
```

- **React frontend:** Renders screens, collects input, and calls the API. It provides usability validation and displays API results; it is not the authority for permissions or inventory rules. Its `frontend/src/` folders separate route definitions and auth state (`app/`), screens (`pages/`), shared shells (`layouts/`), reusable UI (`components/`), API requests (`services/`), and validation helpers (`utils/`). Responsive Login and Register pages use the existing Django session endpoints; registration redirects to Login because it does not create a session. `AuthProvider` restores the in-memory user and memberships from `GET /api/accounts/me/` on startup. Protected workspace routes cover `/dashboard` (Admin analytics KPIs, Recharts visualizations, and low-stock/top-seller tables; Staff workspace overview without restricted metrics), `/products`, `/products/new`, `/products/:productId/edit`, `/categories`, `/suppliers`, `/customers`, `/purchases`, `/purchases/new`, `/purchases/:purchaseId`, `/sales`, `/sales/new`, `/sales/:saleId`, `/reports` (Admin-only inventory/sales reports and CSV exports), `/forecast` (Admin-only moving-average demand forecast and reorder recommendations), and `/assistant` (read-only AI Business Assistant chat). When multiple memberships exist, users select an active business, workspace state resets cleanly, and navigation entries are filtered by that membership's role. This filtering affects presentation only; backend permissions remain authoritative.
- **Django REST Framework backend:** Authenticates users, enforces role and business access, validates requests, applies business rules, and returns API responses.
- **PostgreSQL database:** Stores users, business records, transactions, and inventory state with relational constraints and transaction support.

The browser is an untrusted client. Every protected read and write is authorized by the backend and scoped to the user's business membership.

## Planned backend modules

The Django backend is organized as a set of business-focused apps. Initial data models are implemented for the core MVP records:

- `accounts`: the custom `User` model (based on Django's `AbstractUser`), businesses, business memberships, owner registration, Django session login/logout/current-session lookup, and reusable business membership/Admin DRF permission checks. JWT is not used.
- `inventory`: products, categories, and stock movements. Business-scoped Category and Product ViewSets apply membership permissions and queryset scoping, support search/filtering and pagination, and archive on Admin-only `DELETE`. Product stock is read-only through these catalog endpoints; purchase/sale services change stock and record its movement.
- `suppliers` and `customers`: business-scoped contact records and CRUD ViewSets. Their endpoints assign the business from trusted serializer context, reject client-supplied business IDs, require a name, support name search and archive filtering, and archive on Admin-only `DELETE`.
- `orders`: business-scoped purchase and sale list, detail, and creation endpoints and services. They validate active, same-business line items and contacts, atomically update transaction records, product quantities, and the stock-movement ledger, and expose immutable transaction history (`GET` list/detail, `POST` create). Sales lock products in ascending ID order and recheck stock while holding those locks.
- **API reference:** `drf-spectacular` generates the OpenAPI schema at `/api/schema/` and serves Swagger UI at `/api/docs/`.
- `analytics`: Admin-only ORM aggregation endpoints for dashboard KPIs, Recharts series (`sales_by_date`, `stock_by_category`), top-selling products, low-stock items, inventory/sales reports, formula-escaped CSV exports, and read-only moving-average demand forecasting (`forecasting.py`, `FR-22`).
- `ai_assistant`: read-only Google Gemini API integration (`FR-23`) using backend-only credentials (`GEMINI_API_KEY`), grounded on authorized `analytics` summaries, scoped by business membership and role (`IsBusinessMember`, blocking Staff access to Admin financial `sales_summary` data), and protected by DRF `ScopedRateThrottle`.

Supplier/customer, catalog, purchase/sale list/detail/create, Admin analytics/CSV export/demand-forecast, and AI Business Assistant APIs are implemented; stock-movement listing, transaction correction workflows, and member/settings management remain to be implemented. Other business-resource endpoints must apply membership/role permissions and scope their queries. Business and membership models are assigned to `accounts`.

## Request flow

1. A user interacts with a React screen.
2. The frontend sends an HTTP request to a Django REST Framework endpoint.
3. Authentication identifies the user; backend permissions check the user's role and business access.
4. The serializer validates the request data.
5. A view or service applies business rules and uses the Django ORM.
6. PostgreSQL persists the result. Purchase and sale creation use a database transaction; affected product rows are locked in a consistent order, and sales recheck available stock under those locks.
7. The API returns a response, which the frontend displays.

## Data and trust boundaries

- The browser and its submitted data are untrusted.
- The backend is responsible for validation, authorization, and all inventory decisions.
- Every business-owned query and mutation must be scoped to the authorized business.
- Django reads its secret key, debug flag, allowed hosts, and database connection values from environment-specific configuration (`backend/.env` locally, deployment environment variables in hosted environments). The local `.env` is ignored by Git; only a placeholder template is committed.
- Session-cookie login uses CSRF protection. Browser clients first obtain a CSRF token from the login endpoint and send it with the login POST. The current-session endpoint verifies the cookie and returns safe account/membership data; React auth state is restored from this response and is not itself an authorization boundary.
- The AI Business Assistant calls Google Gemini over HTTPS from Django only, using `GEMINI_API_KEY` from `backend/.env` and trimmed authorized business context; it is read-only and cannot change business records.
- Redis/Celery and Kubernetes are not part of the core MVP request path.

## Deployment direction

During development, the frontend, backend, and database may run as separate local processes. Docker Compose and cloud deployment are planned for later milestones. Redis/Celery and Kubernetes are optional extensions and are not required to establish the MVP architecture.

## Architecture decisions to revisit

- Django session authentication is selected for the current API; review cookie lifetime and cross-origin behavior when deploying.
- Decide whether the frontend and API share an origin in production; this affects CORS and cookie/token handling.
- Revisit separate deployment or service boundaries only if operational needs justify the extra complexity.
