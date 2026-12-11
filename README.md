# StockFlow AI

StockFlow AI is an inventory and business operations web application for small businesses. It gives business owners and staff one place to manage products, categories, suppliers, and customers, record purchases and sales with atomic stock updates, view analytics dashboards and CSV reports, estimate demand using moving averages, and ask a read-only AI assistant grounded on authorized business data.

## Implemented Capabilities

- **Accounts & multi-business access:** Owner registration (`POST /api/accounts/register/`) atomically creates a custom `accounts.User`, a `Business`, and its initial `admin` `BusinessMembership`. Session login/logout and session restoration (`GET /api/accounts/me/`) use Django session cookies and CSRF protection (`X-CSRFToken`). Users with multiple memberships can switch their active business in the UI, and every API request enforces membership and role permissions (`IsBusinessMember` or `IsBusinessAdmin`) scoped to the URL `business_id`.
- **Catalog & contacts management:** Business-scoped CRUD APIs and React pages for Categories, Products, Suppliers, and Customers with search, filtering, pagination (20 per page, max 100), and Admin-only soft archiving (`DELETE` sets `is_archived=true`). Product `quantity_on_hand` is read-only through catalog endpoints; SKU uniqueness per business, nonnegative prices/reorder levels, and active category rules are enforced by serializers and database constraints.
- **Purchases & sales workflows:** Multi-item Purchase and Sale creation, listing, and detail inspection (`GET` list/detail, `POST` create; `PUT`/`PATCH`/`DELETE` return `405 Method Not Allowed`). Transactions store submitted unit costs/prices as historical snapshots and atomically update `Product.quantity_on_hand` and the `StockMovement` ledger inside `transaction.atomic()`. Sales lock affected product rows in ascending ID order (`select_for_update()`) and recheck available stock under lock to prevent overselling under concurrent requests.
- **Admin analytics, reports & CSV export:** Admin-only (`IsBusinessAdmin`) PostgreSQL/ORM aggregation endpoints and React views for dashboard KPIs (total products, cost stock value, sales revenue, low-stock count), Recharts visualizations (sales revenue by date, stock value by category), top-selling products, low-stock watchlist, Inventory and Sales reports (with date and low-stock filters), and formula-injection-safe CSV exports.
- **Demand forecasting (advisory, read-only):** Admin-only moving-average demand forecasting (`GET /api/businesses/<business_id>/analytics/forecast/`) over a configurable lookback window (1–365 days, default 30) and forecast horizon (1–90 days, default 14), calculating average daily demand, estimated demand, days of stock remaining, stockout risk (`high`, `medium`, `low`), and recommended reorder quantities without modifying stock.
- **AI Business Assistant (advisory, read-only):** Rate-limited (`ScopedRateThrottle`, default `20/hour`) Google Gemini API integration (`POST /api/businesses/<business_id>/ai-assistant/chat/`) using backend-only credentials (`GEMINI_API_KEY`). Accessible to business members (`IsBusinessMember`), grounded on verified backend summaries, and role-scoped (Admins can access `sales_summary`, `low_stock`, `forecast_explain`, and `general`; Staff receive low-stock and forecast explanations while `sales_summary` returns `403` and financial totals are omitted).

Accounting, payment processing, and e-commerce are outside the project scope.

## Technology and Architecture

- **Frontend:** React 19, Vite 8, React Router 7, Recharts 3
- **Backend:** Django 6, Django REST Framework 3, `drf-spectacular` (OpenAPI 3 + Swagger UI)
- **Database:** PostgreSQL (`psycopg2-binary`)
- **AI Integration:** Google Gemini REST API (`generateContent`) called from Django over HTTPS

The backend is structured as a modular monolith with seven Django apps: `accounts`, `inventory`, `suppliers`, `customers`, `orders`, `analytics`, and `ai_assistant`.

The frontend source under `frontend/src/` is organized by responsibility:
- `app/`: routing (`App.jsx`), `AuthProvider` session state (`AuthContext.jsx`), and `ProtectedRoute.jsx`
- `layouts/`: `AuthLayout.jsx` and `DashboardLayout.jsx` (header business switcher, role-filtered sidebar navigation, sign out)
- `pages/`: `LoginPage`, `RegisterPage`, `DashboardPage`, `ProductsPage`, `ProductFormPage`, `CategoriesPage`, `SuppliersPage`, `CustomersPage`, `PurchasesPage`, `PurchaseFormPage`, `PurchaseDetailPage`, `SalesPage`, `SaleFormPage`, `SaleDetailPage`, `ReportsPage`, `ForecastPage`, and `AssistantPage`
- `components/`: reusable controlled form fields (`FormField`), `StatusBanner`, `ConfirmDialog`, `PaginationControls`, `SimpleEntityManager`, `TransactionListView`, `TransactionDetailView`, `TransactionFormView`, and `Navigation`
- `services/`: centralized `apiRequest` / `downloadApiFile` helpers plus `auth`, `businessResources`, `inventory`, `contacts`, `orders`, `analytics`, and `aiAssistant`
- `utils/`: client-side validation and exact decimal/payload builders (`validation.js`)

## Documentation

- [Problem statement](docs/01-requirements/problem-statement.md)
- [Functional requirements](docs/01-requirements/functional-requirements.md)
- [Non-functional requirements](docs/01-requirements/non-functional-requirements.md)
- [System architecture](docs/02-architecture/system-architecture.md)
- [Database design and ER diagram](docs/03-database-design/database-design.md)
- [API endpoint reference](docs/api-reference.md)
- [Day 1 learning journal](docs/04-learning-journal/day-01.md)
- [Day 2 learning journal](docs/04-learning-journal/day-02.md)
- [Day 3 learning journal](docs/04-learning-journal/day-03.md)
- [Day 4 learning journal](docs/04-learning-journal/day-04.md)
- [Day 5 learning journal](docs/04-learning-journal/day-05.md)
- [Day 6 learning journal](docs/04-learning-journal/day-06.md)
- [Day 7 learning journal and API documentation](docs/04-learning-journal/day-07.md)
- [Day 8 learning journal](docs/04-learning-journal/day-08.md)
- [Day 9 learning journal](docs/04-learning-journal/day-09.md)
- [Day 10 learning journal](docs/04-learning-journal/day-10.md)
- [Day 11 learning journal](docs/04-learning-journal/day-11.md)
- [Day 12 learning journal](docs/04-learning-journal/day-12.md)
- [Day 13 learning journal](docs/04-learning-journal/day-13.md)
- [Day 14 learning journal](docs/04-learning-journal/day-14.md)

## Getting Started

### 1. Install backend dependencies and configure environment

Backend dependencies are declared in [`backend/requirements.txt`](backend/requirements.txt). From the repository root:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

If `backend/.env` already exists, do not overwrite it; add any missing keys instead. Configure:
- `SECRET_KEY`: unique Django secret key (required; startup fails if missing or blank). You can generate one via `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`.
- `DEBUG`: strictly `true` or `false` (defaults to `false` if unset).
- `ALLOWED_HOSTS`: comma-separated hostnames (e.g., `localhost,127.0.0.1`).
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`: local PostgreSQL connection settings.
- `GEMINI_API_KEY` (optional): Google Gemini API key for live AI Business Assistant requests (when blank, the assistant endpoint returns `503 Service Unavailable`). Optional overrides: `GEMINI_MODEL` (default `gemini-2.5-flash`), `AI_ASSISTANT_TIMEOUT_SECONDS` (default `20`), and `AI_ASSISTANT_RATE_LIMIT` (default `20/hour`).

Never commit `backend/.env`, passwords, database credentials, or API keys to Git.

### 2. Run database migrations and start Django

From `backend/`:

```powershell
..\venv\Scripts\python.exe manage.py check --database default
..\venv\Scripts\python.exe manage.py migrate
..\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### 3. Run the frontend

From `frontend/`:

```powershell
npm.cmd ci
npm.cmd run dev
```

Vite proxies `/api` requests to `http://127.0.0.1:8000`, keeping browser session cookies and CSRF tokens same-origin in local development. See [`frontend/README.md`](frontend/README.md) for frontend routes and checks.

### 4. API Schema and Interactive Docs

With Django running at `http://127.0.0.1:8000`:
- Swagger UI: [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/)
- OpenAPI schema: [http://127.0.0.1:8000/api/schema/](http://127.0.0.1:8000/api/schema/)
- Detailed payloads and examples: [`docs/api-reference.md`](docs/api-reference.md)

The OpenAPI schema exposes **23** implemented paths across accounts, catalog, contacts, orders, analytics/forecasting, and the AI Business Assistant.

### 5. Verification Commands

From `backend/`:

```powershell
..\venv\Scripts\python.exe manage.py check --database default
..\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
..\venv\Scripts\python.exe manage.py spectacular --file "$env:TEMP\stockflow-openapi.yaml" --validate
..\venv\Scripts\python.exe manage.py test --verbosity 2
```

From `frontend/`:

```powershell
npm.cmd run build
npm.cmd run lint
npm.cmd test
```

The backend test suite contains **117 tests** (including PostgreSQL `ConcurrentSaleTests`, catalog/contact/order isolation tests, analytics/CSV export tests, moving-average forecast tests, mocked AI assistant security/rate-limit tests, and OpenAPI docs tests). The frontend suite runs **13 Node unit tests** (`node --test`) alongside the Vite production build and ESLint.
