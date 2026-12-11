# StockFlow AI

StockFlow AI is a planned inventory and business operations platform for small businesses. It aims to help business owners and staff manage products, record purchases and sales, track stock changes, and review basic business reports.

## Status

**Initial data models, owner registration, session authentication, reusable role permission checks, catalog/contact management, purchase/sale listing, detail, and creation workflows, Admin dashboard analytics, reports, CSV exports, moving-average demand forecasting, and a read-only AI Business Assistant are in place.** Business-scoped Category, Product, Supplier, Customer, Purchase, and Sale APIs enforce business membership; analytics, CSV export, and demand-forecast endpoints enforce Admin membership (`IsBusinessAdmin`); and the AI Business Assistant enforces `IsBusinessMember` while restricting financial sales summaries to Admins. Product stock is read-only through the catalog API; purchases increase stock and record positive movements, while sales decrease stock, record negative movements, and reject insufficient inventory. Each transaction and its stock changes are atomic, and sales lock affected product rows in ID order. Both demand forecasting and the AI assistant are read-only and advisory. Stock-movement listing and member/settings management are still to be implemented. Registration creates a user, a business, and its initial Admin membership. Login and logout use Django sessions.

## Who it is for

- **Business owners or operations managers (Admin):** Manage business access, oversee inventory workflows, and review reports.
- **Inventory, purchasing, or sales staff (Staff):** Maintain day-to-day records and process purchases and sales within their permissions.

## Planned MVP

- Owner signup creates the first business and its initial Admin membership.
- Admins can add members and assign Admin or Staff roles; access is scoped to each business.
- Admins and Staff can manage products, categories, suppliers, and customers.
- Users can record multi-item purchases and sales. Stock updates and movement history are handled together, and sales cannot oversell available stock.
- Admins can view a dashboard, basic inventory and sales reports, and export reports as CSV.

Accounting, payments, and e-commerce are outside the project scope. Docker, CI/CD, and a deployment demonstration are later delivery milestones; Celery notifications and Kubernetes are optional extensions.

## Planned technology and architecture

- **Frontend:** React
- **Backend:** Django and Django REST Framework
- **Database:** PostgreSQL

The frontend source is organized under `frontend/src/`: `app/` owns routing and auth state, `pages/` holds screens, `layouts/` provides shared page shells, `components/` contains reusable UI, `services/` contains API request helpers, and `utils/` holds form validation helpers.

Login and registration pages use the existing session-based account API and have responsive form layouts.

The protected workspace includes a responsive shell and connected screens for Dashboard (`/dashboard`, showing Admin KPIs, Recharts visualizations, top-selling products, and low-stock watchlist, or a non-metric workspace view for Staff), Products (`/products`, `/products/new`, `/products/:productId/edit`), Categories (`/categories`), Suppliers (`/suppliers`), Customers (`/customers`), Purchases (`/purchases`, `/purchases/new`, `/purchases/:purchaseId`), Sales (`/sales`, `/sales/new`, `/sales/:saleId`), Admin-only Reports & CSV Export (`/reports`), Admin-only Demand Forecast (`/forecast`), and AI Business Assistant (`/assistant`) with search, filtering, pagination, dynamic line items, available stock display, controlled validation, and Admin-only archive confirmation on catalog/contact records. Its Sign out control ends the session through Django. For users with multiple business memberships, the header provides an active-business selector that reloads workspace data and filters navigation using the selected membership role; backend permissions remain authoritative.

The backend is planned as a modular monolith: one Django application organized into business-focused modules. The browser communicates with the API; the backend enforces authorization and inventory rules and uses PostgreSQL for persistent data.

## Documentation

- [Problem statement](docs/01-requirements/problem-statement.md)
- [Functional requirements and MVP scope](docs/01-requirements/functional-requirements.md)
- [Non-functional requirements](docs/01-requirements/non-functional-requirements.md)
- [System architecture](docs/02-architecture/system-architecture.md)
- [Database design and ER diagram](docs/03-database-design/database-design.md)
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

## Getting started

### Run the frontend

The React application is in `frontend/`. From the repository root, install its dependencies and start the Vite development server:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Use the local URL printed by Vite. To check the frontend, run `npm.cmd run build`, `npm.cmd run lint`, and `npm.cmd test` from `frontend`. See the [frontend README](frontend/README.md) for details.

To use the Login and Register forms, also run Django at `http://127.0.0.1:8000` in another terminal. Vite proxies frontend `/api` requests to that server.

### Install backend dependencies

The backend dependencies are declared in `backend/requirements.txt`. From the repository root, create the virtual environment if needed and install the dependencies:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### Configure environment variables

Django reads environment variables from `backend/.env`. From the repository root, copy the example file the first time you set up the project:

```powershell
Copy-Item backend\.env.example backend\.env
```

If `backend/.env` already exists, do not overwrite it; add any missing settings to that file instead.

Set `SECRET_KEY` to a unique generated value. For example, run this from the `backend` directory and copy the output into `backend/.env`:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Set `DB_*` values to match your local PostgreSQL configuration, and optionally set `GEMINI_API_KEY` (and `GEMINI_MODEL`, defaulting to `gemini-2.5-flash`) if you want to test live AI Business Assistant responses. `DEBUG` accepts only `true` or `false` (the example enables it for local development), and `ALLOWED_HOSTS` is a comma-separated list such as `localhost,127.0.0.1`. In deployment, set these values in the hosting environment; use `DEBUG=false` and the real hostnames. The application refuses to start if `SECRET_KEY` is missing or blank.

The `.env` file is ignored by Git. Keep real secrets and database passwords there locally or in deployment secret configuration, and never put them in `.env.example`.

The custom `accounts.User` model is configured and included in the initial accounts migration. The existing local database was migrated before this change and still has the old schema; do not expect a regular `migrate` to convert it. To use the new model locally, point `DB_NAME` at a new empty PostgreSQL database and run `python manage.py migrate` from `backend`. The old database is left untouched. Persistent registration tests cover successful creation of the user, business, and initial Admin membership; password validation; duplicate usernames; missing fields; malformed email; and rejection of client-supplied business and role fields. The full backend test suite contains 117 tests, including a PostgreSQL-only concurrent-sale test, analytics/CSV export tests, moving-average forecast tests, mocked AI Business Assistant security/rate-limit tests, and API documentation tests. Django and migration checks pass.

### Register a business owner

The public registration endpoint is `POST /api/accounts/register/`. Send a JSON body with `username`, `password`, `business_name`, and optionally `email`. Django's configured password validators apply. The server creates the user, business, and Admin membership together; it does not accept a client-selected role or business ID, and it does not issue a login token.

Successful requests return `201 Created` with the new user, business, and `admin` role. Validation errors return `400 Bad Request`; the password is never included in the response.

### Record or inspect purchases and sales

Authenticated Admin and Staff members can list, inspect, and create transactions within their business:

- `GET /api/businesses/<business_id>/purchases/` and `GET /api/businesses/<business_id>/purchases/<purchase_id>/`
- `POST /api/businesses/<business_id>/purchases/`
- `GET /api/businesses/<business_id>/sales/` and `GET /api/businesses/<business_id>/sales/<sale_id>/`
- `POST /api/businesses/<business_id>/sales/`

Each request must include a nonempty `items` list. A purchase item requires `product`, positive `quantity`, and `unit_cost`; a sale item requires `product`, positive `quantity`, and client-submitted `unit_price`. The submitted costs and prices are stored on the transaction items as historical snapshots. `supplier` on a purchase and `customer` on a sale are optional. The server takes the business from the URL and rejects cross-business references.

Purchase and sale details, stock updates, and stock-movement records are committed together or rolled back together. Sales recheck stock while holding PostgreSQL row locks, so concurrent requests cannot both sell the same remaining stock. See the [Day 6 journal](docs/04-learning-journal/day-06.md) for request examples and the internal flow.

### API reference

With the backend running at `http://127.0.0.1:8000`, browse the API in [Swagger UI](http://127.0.0.1:8000/api/docs/) or fetch the machine-readable OpenAPI schema at `http://127.0.0.1:8000/api/schema/`. The schema describes the implemented endpoints; it does not imply that planned transaction listing or reporting routes exist.

For Postman setup, request methods, required fields, query parameters, and example payloads, see the [API endpoint reference](docs/api-reference.md).

### Log in

The login endpoint is `POST /api/accounts/login/`. First, send `GET /api/accounts/login/` to obtain a CSRF token and cookie. Then submit JSON containing `username` and `password`, including the token in the `X-CSRFToken` header. On success, the server sets a Django session cookie and returns safe user and business-membership details plus a refreshed CSRF token. Invalid credentials return a generic `401 Unauthorized`; no JWT is issued.

To restore or verify an existing browser session, call `GET /api/accounts/me/` with the session cookie. It returns the signed-in user's safe details, ordered business memberships, and a CSRF token; an unauthenticated request is rejected. The React `AuthProvider` makes this request on app startup and stores the result in memory, so a page refresh restores client-side auth state without storing credentials in local storage.

### Log out

Send `POST /api/accounts/logout/` with the current session cookie and a valid `X-CSRFToken` header. The endpoint returns `204 No Content` and invalidates that browser session. Other sessions on other browsers or devices are not affected.

### Verify the PostgreSQL connection

With the project's Python environment active, run these commands from the `backend` directory:

```powershell
python manage.py check --database default
python manage.py shell -c "from django.db import connection; cursor = connection.cursor(); cursor.execute('SELECT 1'); print('Database query result:', cursor.fetchone()[0])"
```

The first command should report no system-check issues, and the second should print `Database query result: 1`. The query is read-only and confirms Django can connect to the configured database and execute a simple statement. If either command fails, check that PostgreSQL is running and that the `DB_*` values in `backend/.env` match your local database. Never share or commit those credentials.

Never commit passwords, database credentials, API keys, or other secrets to this repository.
