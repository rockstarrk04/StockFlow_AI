# System Architecture

## Architecture Style

StockFlow AI is implemented as a **modular monolith**: one Django REST Framework deployment organized into seven business-focused apps, paired with a React + Vite single-page frontend and a PostgreSQL database.

## High-Level Components

```mermaid
flowchart LR
    user[Business user] --> browser[Web browser]
    browser --> react[React + Vite frontend]
    react -->|Same-origin /api JSON + session cookie + CSRF| api

    subgraph backend["Django REST Framework modular monolith"]
        api[URL Router & Views] --> auth[Session Auth + IsBusinessMember / IsBusinessAdmin]
        auth --> validation[DRF Serializers & Query Parsers]
        validation --> services[Services: orders, analytics, forecasting, ai_assistant]
        services --> modules[accounts, inventory, suppliers, customers, orders, analytics, ai_assistant]
        modules --> orm[Django ORM]
    end

    orm -->|Queries, locks & transactions| db[(PostgreSQL)]
    db -->|Results| orm
    services -->|HTTPS + x-goog-api-key| gemini[Google Gemini API]
    gemini -->|Grounded text answer| services
    api -->|JSON or text/csv response| react
```

- **React frontend (`frontend/`):** Renders screens, handles client-side usability validation, and communicates with Django via `/api/...` (proxied by Vite in local dev). Folders under `frontend/src/` separate routing and in-memory auth (`app/`), shared page shells (`layouts/`), screens (`pages/`), reusable UI (`components/`), API helpers (`services/`), and validation utilities (`utils/`).
- **Django REST Framework backend (`backend/`):** Authenticates sessions, checks per-business membership and role permissions, validates input, runs business logic and ORM aggregations, and serves JSON or CSV responses.
- **PostgreSQL database:** Stores users, businesses, memberships, catalog, contacts, transactions, and stock movements with relational constraints, `PROTECT` foreign keys, and row-level locking (`select_for_update()`).

## Implemented Backend Modules

1. **`accounts`:** Custom `User` (`AbstractUser`), `Business`, `BusinessMembership` (`admin` / `staff` per business), atomic owner registration (`POST /api/accounts/register/`), CSRF-protected session login (`GET`/`POST /api/accounts/login/`), current-session lookup (`GET /api/accounts/me/`), session logout (`POST /api/accounts/logout/`), and reusable `IsBusinessMember` / `IsBusinessAdmin` DRF permissions.
2. **`inventory`:** `Category`, `Product`, and `StockMovement` models, `BusinessScopedModelSerializer` / `BusinessScopedModelViewSet`, `InventoryPagination` (20 default, 100 max), search/category/archive filters, and Admin-only soft archiving (`DELETE`). Product `quantity_on_hand` is read-only through catalog endpoints, and `(business, sku)` uniqueness and active-category rules are enforced.
3. **`suppliers` & `customers`:** Business-scoped `Supplier` and `Customer` models and CRUD ViewSets reusing `BusinessScopedModelViewSet` and `BusinessScopedModelSerializer` (name search, archive filter, Admin-only archive).
4. **`orders`:** `Purchase`, `PurchaseItem`, `Sale`, and `SaleItem` models; immutable `PurchaseViewSet` and `SaleViewSet` (`GET` list/detail, `POST` create, `405` on `PUT`/`PATCH`/`DELETE`); and atomic `create_purchase` / `create_sale` services (`transaction.atomic()`, ordered `select_for_update()` product locks, duplicate-line stock checks, and synchronized `StockMovement` ledger entries).
5. **`analytics`:** Admin-only (`IsBusinessAdmin`) ORM aggregation views and services (`services.py`, `forecasting.py`) providing dashboard KPIs, Recharts time-series/category data, top-selling products, low-stock watchlist, Inventory and Sales reports, formula-escaped CSV exports, and read-only moving-average demand forecasting (`FR-22`).
6. **`ai_assistant`:** Rate-limited (`ScopedRateThrottle`, `20/hour` default) Google Gemini API integration (`POST /api/businesses/<business_id>/ai-assistant/chat/`) using backend-only credentials (`GEMINI_API_KEY`), grounded on authorized `analytics` context, enforcing `IsBusinessMember` and blocking Staff access to Admin-only `sales_summary` data (`FR-23`).
7. **API schema & documentation:** `drf-spectacular` serves the OpenAPI schema (`GET /api/schema/`) and Swagger UI (`GET /api/docs/`) covering **23** paths.

## Request Flow

1. User interacts with a React screen (e.g., recording a sale, viewing reports, or asking the AI assistant).
2. React sends an HTTP request to `/api/...` with `credentials: 'include'` (and `X-CSRFToken` on unsafe methods).
3. Django `CsrfViewMiddleware` and DRF `SessionAuthentication` authenticate the session; `IsBusinessMember` or `IsBusinessAdmin` verifies the user's membership and role for the `business_id` URL parameter.
4. Serializers or query parsers validate input and reject unexpected/read-only fields or cross-business references.
5. ViewSets or services execute ORM queries, atomic row-locked writes (`orders`), SQL aggregations (`analytics`), or grounded Gemini HTTPS calls (`ai_assistant`).
6. Django returns JSON (or `text/csv` for report exports) to React for display.

## Data and Trust Boundaries

- The browser is untrusted; frontend validation and role-filtered sidebar links are usability conveniences only.
- Every business-owned query and mutation is scoped by `business_id` on the server.
- Secrets (`SECRET_KEY`, `DB_PASSWORD`, `GEMINI_API_KEY`) live only in `backend/.env` (or process environment variables) and are never sent to the client or committed to Git.
- Both demand forecasting and the AI Business Assistant are strictly read-only and cannot modify `Product` stock or transaction records.
