# StockFlow AI - Project Memory

This file is a concise handoff for future project sessions. Detailed requirements and diagrams remain the source of truth; update this summary when an approved decision changes.

## Current task

- **Completed documentation status correction (2026-12-11):** Confirmed Day 6 and database-design docs accurately explain atomic sale flow and PostgreSQL row locking; corrected the stale memory current-state claim. `git diff --check` passed; no source changes or tests were needed.
- **Completed transaction price snapshots (2026-12-11):** Approved policy requires the client to submit the actual sale unit price; purchase unit cost is also required. Both values are stored as historical line-item snapshots and are not recalculated from product catalog prices. The order/inventory suites pass 47 tests, including required-price and snapshot-retention cases; Django checks and migration consistency pass. Updated Day 6, functional requirements, database design, and this handoff; no production-code or schema changes were needed.
- **Completed sale rollback coverage (2026-12-11):** Added a failure-injection test proving a partially processed sale rolls back its header, item, stock update, and movement. The order/inventory suites now pass 46 tests; Django checks, migration consistency, and `git diff --check` pass. Updated Day 6 verification documentation; production code and schema were unchanged.
- **Completed Day 6 validation coverage follow-up (2026-12-11):** The request validation was already implemented in the purchase/sale serializers and services; added tests for zero/negative quantities, nonexistent/archived products in both workflows, empty purchases, and cross-business suppliers/customers. All 45 order/inventory tests passed; Django checks and migration consistency passed. No production-code or schema changes were needed for this follow-up.
- **Completed Day 6 purchase/sale creation APIs (2026-12-10):** Added business-scoped POST routes with trusted business context, active same-business validation, atomic stock and movement updates, and PostgreSQL row locking for sales. Product quantity is read-only through the product API. The order/inventory suites passed 45 tests after the validation coverage follow-up, including multi-item purchases, rollback, and concurrent-sale cases; `manage.py check` and `makemigrations --check --dry-run` passed. Added Day 6 learning notes and updated current architecture/requirements/database docs. Transaction history read endpoints and reports remain future work.
- **Completed Day 5 supplier/customer APIs (2026-12-10):** Added business-scoped Supplier and Customer ViewSets and router endpoints. Admin/Staff can list, create, retrieve, and update records; only Admin can archive with `DELETE`. Search and archive filtering follow inventory conventions. Serializers set business from trusted context and reject client-selected business IDs. Twenty-six focused tests passed; `manage.py check` and `makemigrations --check --dry-run` passed. No model or migration changes were needed.
- **Completed inventory APIs (2026-12-10):** Added business-scoped Category and Product ViewSets/routes, existing member/Admin permissions, search, category/archive filters, and page-number pagination (20 default, max 100). Admin-only `DELETE` archives; archived records are hidden by default. The serializers use server-controlled business context. Twenty-eight inventory tests cover CRUD, validation, business isolation, search/filtering, archive behavior, and pagination; `makemigrations --check --dry-run` and `manage.py check` passed. The full suite was not rerun.
- **Completed Day 4 flow documentation (2026-12-10):** Expanded `docs/04-learning-journal/day-04.md` to explain the implemented HTTP request → URL → ViewSet → Serializer → Model → Database → Response flow and record verified inventory checks.
- **Completed inventory serializers (2026-12-10):** Added `CategorySerializer` and `ProductSerializer`. Product prices reject negative values; category assignment and instance updates are checked against the trusted business in serializer context; client-supplied/read-only fields are rejected. These serializers are used by the inventory ViewSets.
- **Completed Product pricing fields (2026-12-10):** Added `cost_price` and `selling_price` to `inventory.Product` as two-decimal `DecimalField`s defaulting to `0.00`; migration `0003_product_cost_price_product_selling_price` was generated. Two focused inventory tests passed, `makemigrations --check --dry-run` reported no changes, and `manage.py check` reported no issues. The full suite was not rerun.
- **Deliverable audit (2026-12-10):** Registration's success path passed one isolated API smoke test. Login establishes a Django session and returns a CSRF token, not authentication tokens. Category/Product APIs apply the business permission classes and queryset scoping; other business-resource APIs remain future work.
- **Completed:** Added reusable business-scoped DRF permissions: `IsBusinessMember` permits Admin/Staff memberships and `IsBusinessAdmin` permits only Admin membership for the business ID in the URL. They are used by the inventory ViewSets as well as tested on protected views.
- **Completed:** Added authenticated `POST /api/accounts/logout/` for the Django session strategy. It is CSRF-protected, calls Django logout to flush the current session, and returns `204`; other browser/device sessions are unaffected. Seven focused login/logout tests passed on an isolated PostgreSQL test database.
- **Completed:** Implemented session-cookie login at `GET`/`POST /api/accounts/login/`. GET provides a CSRF token; POST authenticates username/password through Django, rejects inactive users with a generic 401, establishes a session, and returns safe user/membership details. CSRF is enforced. Four focused login tests passed on an isolated PostgreSQL test database.
- **Completed:** Implemented public owner registration at `POST /api/accounts/register/`. The endpoint validates username, optional email, password, and business name; creates the custom User, Business, and initial Admin membership atomically; rejects client-supplied role/business IDs; and returns safe details without a token. A temporary isolated API smoke test verified successful registration, creation of the Admin membership, and a `201` response. The current accounts test files do not include persistent registration-specific tests.
- **Completed:** Added `accounts.User` based on Django's `AbstractUser`, configured `AUTH_USER_MODEL`, placed the custom User in the initial accounts migration, registered it with Django admin, and added focused user/password tests. Django checks and migration consistency passed; two tests passed against an isolated PostgreSQL test database with fresh migrations.
- **Important database caveat:** The configured local PostgreSQL database had already recorded the old accounts migrations. It still has `auth_user` and no `accounts_user`; it was left untouched. Use a new empty database to apply the updated initial migration; do not expect the old schema to convert automatically.
- **Completed earlier:** Created initial Django models and migrations for StockFlow's business, membership, inventory, contacts, purchases, sales, and stock movements. Earlier focused model tests used in-memory SQLite. The broader PostgreSQL-backed model test suite remains unrun.
- **Completed:** Verified the configured local PostgreSQL connection using Django's `check --database default` and a read-only `SELECT 1`. Documented the repeatable check in the README; this does not verify a complete local application run or PostgreSQL-backed model tests.
- **Previously completed:** Configured Django's secret key, debug flag, allowed hosts, and existing database settings through environment configuration; documented setup/security behavior and verified parsing plus Django's system check.
- **Ongoing practice:** At task start, record the work in progress here. At completion, update this handoff with verified code/doc changes, checks, and remaining work. Keep it consistent with every project document, but use the detailed documents as the source of truth rather than duplicating them.

## Current state

- The project has seven business-focused Django apps. `accounts` defines a custom `User` based on `AbstractUser`, plus `Business` and `BusinessMembership`; the membership links users to businesses and stores Admin/Staff roles. `inventory` contains Category/Product models, serializers, business-scoped ViewSets, and `StockMovement`; `suppliers` and `customers` contain business-scoped models, serializers, and CRUD APIs; `orders` contains transaction models plus business-scoped purchase/sale creation routes and atomic stock services with row locking. Transaction history read endpoints and reports remain unimplemented. `analytics` and `ai_assistant` remain scaffolds.
- `AUTH_USER_MODEL` is `accounts.User`. The custom User is created in the initial accounts migration. The configured local PostgreSQL database still records the earlier migration history (`auth_user` exists and `accounts_user` does not) and was not reset; use a new empty database to apply the updated initial migration.
- Initial migrations and database constraints cover membership uniqueness/role, business-scoped SKU uniqueness, nonnegative product stock/reorder level, positive transaction quantities, nonnegative transaction-line prices, and the stock-movement source/sign rule. Product cost and selling prices use two-decimal DecimalFields defaulting to 0.00; product quantity is stored, read-only through the product API, and updated by purchase/sale services alongside movements linked to transaction line items.
- Model `clean()` methods validate some cross-business references, but Django `save()` does not call `full_clean()` automatically. Inventory serializers reject negative product prices and validate category/business consistency using authorized business context; contact serializers likewise require trusted business context. Direct ORM writes bypass serializer validation. Category/Product/Supplier/Customer ViewSets apply membership/role checks and business-scoped querysets; supplier/customer lists support name search and archive filtering, and Admin-only `DELETE` archives records. Purchase/sale creation endpoints update stock and movement history atomically, and concurrent sales use row locks to prevent overselling. Transaction history reads and reports remain unimplemented.
- Planned stack: React frontend, Django REST Framework backend, PostgreSQL database.
- Planned backend style: modular monolith, organized around business responsibilities.
- Django loads `SECRET_KEY` (required), `DEBUG` (strict `true`/`false`, default `false`), `ALLOWED_HOSTS` (comma-separated), and database settings from environment variables, including `backend/.env`. `backend/.env.example` provides placeholders; the actual local `.env` is ignored by Git. DRF uses Django session authentication; login is CSRF-protected and JWT is not currently used.
- Django's system check passed with environment overrides. Environment parsing was verified for true/false values, comma-separated hosts, invalid `DEBUG`, and a missing `SECRET_KEY`. The configured local PostgreSQL connection passed `check --database default` and a read-only `SELECT 1`. Before the Product price and inventory API work, the full Django test suite passed 13 tests; the inventory suite now has 22 passing focused tests, including ViewSet behavior. The full suite was not rerun. A separate temporary isolated registration smoke test also passed. The current test files do not include persistent registration or custom-user tests.

## Product purpose and users

StockFlow AI is for small businesses that need a central place to manage products, purchases, sales, stock changes, and basic business reports.

- **Admin:** Business owner or operations manager. Can manage members and business settings, work with business records, archive catalog/contact records, and view reports.
- **Staff:** Inventory, purchasing, or sales worker. Can work with products, categories, suppliers, customers, purchases, and sales, and view stock and transaction history.
- Customers and suppliers are records in the system, not user roles.

Roles belong to a user's `BusinessMembership`, not globally to the User. A person may belong to multiple businesses and have a different role in each. The first demonstration may use one business.

## Approved MVP scope

1. Owner signup creates the first Business and initial Admin membership. Later users receive access after an Admin adds them.
2. Admin and Staff can create, view, and update products, categories, suppliers, and customers. Only Admin can archive these records.
3. Admin and Staff can record multi-item purchases and sales and view stock/transaction history.
4. Purchases increase stock; sales decrease stock. Stock changes and their transaction records must be atomic and traceable.
5. A sale must not oversell available stock, including under concurrent requests.
6. Admin can manage members/roles and supported business settings, and can view the dashboard, reports, and CSV exports. Staff cannot do these Admin-only actions.
7. Historical purchases and sales are retained. The MVP does not support editing, cancelling, or permanently deleting transactions; permanent deletion of records is not supported.

### Later or outside core MVP

- Demand forecasting and the read-only AI business assistant are later features. AI may explain authorized data but must not directly change inventory.
- Accounting, payment processing, and e-commerce are outside the project scope.
- Docker, CI/CD, and a deployment demonstration are later delivery milestones, not prerequisites for completing core inventory workflows.
- Celery notifications and Kubernetes are optional extensions, not core MVP requirements.

## Architecture summary

Browser/React sends HTTPS JSON requests to Django REST Framework. The backend authenticates the user, checks membership and role permissions, validates input, applies business rules, and uses the Django ORM to read/write PostgreSQL. The browser is untrusted; authorization, business rules, and data isolation are enforced by the backend.

The initial model layer is implemented across accounts, inventory, suppliers, customers, and orders. `accounts.User` is the configured custom user; Business and membership models are also assigned to `accounts`. Owner registration and session login/logout are implemented in `accounts`. Category/Product/Supplier/Customer endpoints apply reusable business-membership/Admin permission checks. Purchase/sale creation endpoints apply business membership checks and update stock with movement history atomically; history reads are not implemented. Analytics and the later AI assistant remain scaffolds.

## Conceptual data model

Business, User, BusinessMembership, Category, Product, Supplier, Customer, Purchase, PurchaseItem, Sale, SaleItem, and StockMovement.

- A Business has many memberships, products, categories, suppliers, customers, purchases, sales, and stock movements.
- BusinessMembership connects one User to one Business and stores Admin or Staff. Enforce uniqueness for `(business_id, user_id)`.
- Product belongs to one Business and optionally one Category. SKU is unique within a Business.
- Purchase has one or more PurchaseItems; Sale has one or more SaleItems. Each item refers to one Product.
- Any product on a transaction item must belong to the same Business as the transaction.
- A StockMovement belongs to a Business and Product and references exactly one purchase or sale line item. Purchase deltas are positive and sale deltas negative.

The ER diagram is conceptual and does not show every implemented field or constraint. Current quantity is stored on Product alongside the movement ledger; future transaction services must update both atomically.

## Non-negotiable business and security rules

- Scope every business-owned read and write to the authenticated user's membership. Never trust a client-supplied business ID, role, or hidden UI control as authorization.
- Validate all requests on the backend; frontend validation is only for usability.
- Transaction line-item quantities must be positive; stock must never go below zero.
- Purchase unit costs and actual sale unit prices are required inputs and remain historical snapshots; sale prices are not inferred from the current product selling price.
- Purchase/sale header, line items, stock changes, and movements commit together or roll back together.
- Use database concurrency control so simultaneous sales cannot oversell stock.
- Use decimal arithmetic for monetary values.
- Use framework password hashing. Keep credentials and API keys out of source control; do not expose secrets in logs.
- Preserve transaction history. Future correction/cancellation workflows must be separately designed and auditable.

## Verification expectations

Before calling core workflows complete, test:

- Unauthenticated requests and disallowed Admin/Staff operations.
- Cross-business reads and writes by changing object IDs/request data.
- Purchase stock increase and matching stock movement.
- Sale stock decrease; insufficient-stock rejection leaves all records unchanged.
- Failure/rollback partway through a transaction.
- Concurrent sales against the same starting stock using PostgreSQL.
- Report/export data remains restricted to the Admin's authorized Business.

The docs define planned checks only. Do not claim features pass until code and tests actually verify them.

## Open decisions to preserve

- Exact Admin-editable business settings and owner signup details.
- Production frontend/API origin, session-cookie, and CSRF trusted-origin configuration.
- Archive/restore behavior for records referenced by transactions.
- Reporting periods and currency.
- Returns, cancellations, damaged stock, and manual stock adjustments.
- Whether three decimal places are sufficient for quantities and which unit-of-measure rules apply.
- Currency rules for monetary fields, which currently use two decimal places without a currency field.
- Whether cross-business validation should later be reinforced with database-specific constraints or triggers.
- Supported responsive viewport sizes and numeric performance/availability targets. Performance targets are intentionally deferred until expected usage and deployment are known.

Do not silently resolve these during coding. Raise a concise decision request when one blocks the current task.

## Documentation map

- `README.md`: newcomer overview, current status, MVP, stack, and links.
- `docs/01-requirements/problem-statement.md`: problem, users, outcome, and boundaries.
- `docs/01-requirements/functional-requirements.md`: MVP feature boundary, role matrix, FR-01 to FR-26, acceptance checks.
- `docs/01-requirements/non-functional-requirements.md`: quality/security requirements and suggested verification.
- `docs/02-architecture/system-architecture.md`: modular monolith, Mermaid request-flow diagram, current inventory API implementation, boundaries, and deployment direction.
- `docs/03-database-design/database-design.md`: initial Django model mapping, conceptual ER diagram, relationships, implemented constraints, limitations, and remaining schema decisions.
- `docs/04-learning-journal/day-01.md`: historical Day 1 planning journal; its statement that no application code existed predates the current app scaffolding.
- `docs/04-learning-journal/day-03.md`: custom User foundation, verification, local database migration caveat, and remaining authentication work.
- `docs/04-learning-journal/day-04.md`: Product pricing fields, serializer validation, migration verification, and remaining inventory endpoint work.
- `docs/04-learning-journal/day-05.md`: Supplier/customer CRUD APIs, trusted business context, relationship overview, and verification.
- `docs/04-learning-journal/day-06.md`: Business-scoped purchase/sale creation, atomic stock changes, row locking, rollback, concurrency, and verification.

## Working style for AI-assisted sessions

- The project owner is new to coding and wants to learn, not just receive generated code.
- Before a change: inspect relevant files, explain the task in plain language, give a short plan, list files/risks/verification, and wait for approval.
- After approval: make the smallest focused change, follow repository conventions, and do not invent existing code or setup commands.
- Record task progress in this memory at task start and update it again on completion so it stays synchronized with the current code and all project documents.
- Verify the exact change. State clearly what was and was not tested; never describe planned features as implemented.
- Explain important code or documentation decisions after implementation and ask two short learning questions.
- Prefer small vertical slices, concise responses, focused tests, and existing project documentation over repeating large context.