# StockFlow AI

StockFlow AI is a planned inventory and business operations platform for small businesses. It aims to help business owners and staff manage products, record purchases and sales, track stock changes, and review basic business reports.

## Status

**Initial data models, owner registration, session authentication, and reusable role permission checks are in place.** Business-scoped Category, Product, Supplier, and Customer APIs use server-controlled business context and role permissions. The APIs support search and archive filtering; Admin-only `DELETE` archives records rather than permanently deleting them. Business-scoped purchase and sale creation endpoints now update stock and the movement ledger atomically, and concurrent sales are coordinated with PostgreSQL row locks. Transaction history read endpoints and reporting are still to be implemented. Registration creates a user, a business, and its initial Admin membership. Login and logout use Django sessions.

## Who it is for

- **Business owners or operations managers (Admin):** Manage business access, oversee inventory workflows, and review reports.
- **Inventory, purchasing, or sales staff (Staff):** Maintain day-to-day records and process purchases and sales within their permissions.

## Planned MVP

- Owner signup creates the first business and its initial Admin membership.
- Admins can add members and assign Admin or Staff roles; access is scoped to each business.
- Admins and Staff can manage products, categories, suppliers, and customers.
- Users can record multi-item purchases and sales. Stock updates and movement history are handled together, and sales cannot oversell available stock.
- Admins can view a dashboard, basic inventory and sales reports, and export reports as CSV.

Demand forecasting and the read-only AI business assistant are later features. Accounting, payments, and e-commerce are outside the project scope. Docker, CI/CD, and a deployment demonstration are later delivery milestones; Celery notifications and Kubernetes are optional extensions.

## Planned technology and architecture

- **Frontend:** React
- **Backend:** Django and Django REST Framework
- **Database:** PostgreSQL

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

## Getting started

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

Set the database variables to match your local PostgreSQL configuration. `DEBUG` accepts only `true` or `false` (the example enables it for local development), and `ALLOWED_HOSTS` is a comma-separated list such as `localhost,127.0.0.1`. In deployment, set these values in the hosting environment; use `DEBUG=false` and the real hostnames. The application refuses to start if `SECRET_KEY` is missing or blank.

The `.env` file is ignored by Git. Keep real secrets and database passwords there locally or in deployment secret configuration, and never put them in `.env.example`.

The custom `accounts.User` model is configured and included in the initial accounts migration. The existing local database was migrated before this change and still has the old schema; do not expect a regular `migrate` to convert it. To use the new model locally, point `DB_NAME` at a new empty PostgreSQL database and run `python manage.py migrate` from `backend`. The old database is left untouched. Focused custom-user, registration, and session-login tests passed on separate test databases; migration consistency checks also passed.

### Register a business owner

The public registration endpoint is `POST /api/accounts/register/`. Send a JSON body with `username`, `password`, `business_name`, and optionally `email`. Django's configured password validators apply. The server creates the user, business, and Admin membership together; it does not accept a client-selected role or business ID, and it does not issue a login token.

Successful requests return `201 Created` with the new user, business, and `admin` role. Validation errors return `400 Bad Request`; the password is never included in the response.

### Log in

The login endpoint is `POST /api/accounts/login/`. First, send `GET /api/accounts/login/` to obtain a CSRF token and cookie. Then submit JSON containing `username` and `password`, including the token in the `X-CSRFToken` header. On success, the server sets a Django session cookie and returns safe user and business-membership details plus a refreshed CSRF token. Invalid credentials return a generic `401 Unauthorized`; no JWT is issued.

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
