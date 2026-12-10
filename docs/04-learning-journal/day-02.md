# Day 2 — Django Project Setup and Database Integration

## 1. Today's Objective

Establish the backend foundation for StockFlow AI: prepare a Python environment, configure Django REST Framework and PostgreSQL, organize the backend into focused Django apps, and create the initial data models and migrations.

## 2. Concepts to Learn

- Python virtual environments and dependency management.
- Django projects, settings, and reusable applications.
- Django REST Framework's role in a Django API.
- Django models, migrations, and the ORM.
- Database credentials and other configuration through environment variables.
- The difference between creating migrations and applying them to a live database.

## 3. Technologies and Configuration

| Technology | Purpose |
| --- | --- |
| Python and Django | Backend runtime, project configuration, and ORM. |
| Django REST Framework | Foundation for the backend API. |
| PostgreSQL | Relational database configured as Django's default database. |
| `python-dotenv` | Loads local settings from `backend/.env`. |

The committed template is `backend/.env.example`. The real `backend/.env` is local configuration and must not be copied into source control or shared.

## 4. Task Review

| # | Task | Outcome |
| --- | --- | --- |
| 1 | Set up a Python virtual environment. | No virtual-environment setup is recorded in the repository. Use and verify a project environment before running Django commands. |
| 2 | Install Django and Django REST Framework. | Django REST Framework is configured in the project settings. The current Python interpreter could not import Django, so package availability in the intended environment remains to be verified. |
| 3 | Install PostgreSQL and connect Django. | Django is configured to use PostgreSQL and reads connection values from environment variables. A live connection was not verified in this session. |
| 4 | Create the Django project. | The `backend` Django project and `manage.py` are present. |
| 5 | Create separate Django apps. | `accounts`, `inventory`, `suppliers`, `customers`, `orders`, `analytics`, and `ai_assistant` are present and registered in Django settings. |
| 6 | Configure environment variables. | `backend/.env.example` documents the local settings; `backend/.env` is loaded by the Django settings module. Keep real credentials private. |
| 7 | Create initial models. | Core models are implemented for businesses and memberships, inventory, suppliers, customers, purchases, sales, and stock movements. `analytics` and `ai_assistant` are app scaffolds without persistent models. |
| 8 | Run migrations. | Migration files exist for the implemented models. Applying them to the configured PostgreSQL database was not verified. |
| 9 | Verify the database connection. | Attempted `python manage.py check --database default` from `backend`; it stopped because Django was not installed in the active interpreter. The database connection therefore remains unverified. |

## 5. Initial Model Scope

- `accounts`: `Business` and `BusinessMembership`.
- `inventory`: `Category`, `Product`, and `StockMovement`.
- `suppliers`: `Supplier`.
- `customers`: `Customer`.
- `orders`: `Purchase`, `PurchaseItem`, `Sale`, and `SaleItem`.
- `analytics` and `ai_assistant`: app scaffolds; no persistent models yet.

At the time of Day 2, these were data structures rather than completed API workflows; authentication, authorization, transaction services, stock updates, and reporting were still future work. Purchase/sale creation and stock updates are documented in [Day 6](day-06.md).

## 6. Verification Notes

The attempted Django check failed before Django could load:

```text
ModuleNotFoundError: No module named 'django'
```

This identifies a missing dependency in the active Python interpreter; it does not establish whether PostgreSQL is installed or reachable. After activating the intended project environment and installing the project dependencies, verify the Django configuration and database connection from `backend`:

```powershell
python manage.py check --database default
python manage.py shell -c "from django.db import connection; cursor = connection.cursor(); cursor.execute('SELECT 1'); print('Database query result:', cursor.fetchone()[0])"
```

The second command should print `Database query result: 1`. Only after the environment is ready, apply pending migrations with `python manage.py migrate`. Never include real passwords or secrets in this journal.

## 7. Problems and Solutions

| Problem | Root cause | Next step |
| --- | --- | --- |
| Django management commands could not run. | The active Python interpreter did not have Django installed. | Activate or create the project's virtual environment and install its dependencies, then repeat the checks. |
| PostgreSQL connectivity and migration application could not be confirmed. | The Django check stopped before loading settings or connecting to the database. | Run the connection and migration checks from the configured project environment. |

## 8. Testing and Review

- **Tests performed:** Attempted `python manage.py check --database default`; blocked because Django is unavailable in the active interpreter.
- **Database verification:** Not completed.
- **Migration application:** Not verified against PostgreSQL.
- **Status:** Backend structure and configuration are present; environment and live database setup still need verification.

## 9. Human vs AI Contribution

This journal entry was prepared with AI assistance based on the repository structure and the attempted Django check. The project owner should review the task outcomes, complete the environment and database verification, and add notes about their own work and understanding.

## 10. What I Can Explain Independently

After review, explain how Django settings load local environment values, how models become migration files, and why generating migrations is different from applying them to PostgreSQL.

## 11. Revision Required

- Record the Python version and dependencies used for the backend environment.
- Confirm PostgreSQL is installed and the values in the local `.env` match the development database.
- Run and record the Django system check, database connection query, and migrations.
- Decide how backend dependencies will be documented for reproducible setup.

## 12. GitHub Commit

Record the commit message after the backend environment and database setup have been reviewed.

## 13. Tomorrow's Objective

Continue backend implementation after the Python environment, PostgreSQL connection, and initial migrations have been verified.
