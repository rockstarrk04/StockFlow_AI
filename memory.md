# StockFlow AI - Project Memory

This file is a concise handoff for future project sessions. Detailed requirements and diagrams remain the source of truth; update this summary when an approved decision changes.

## Current task

- **Completed Day 10 Inventory, supplier, and customer UI (2026-12-11):** Hardened `ProductSerializer` (`reorder_level >= 0`, `(business, sku)` uniqueness 400 validation, active-category checks on assignment, and `Mapping` input guard in `BusinessScopedModelSerializer`) with 4 new tests. Built controlled React screens and reusable components (`FormField` controlled input/select/textarea support, `StatusBanner`, `ConfirmDialog`, `PaginationControls`, `SimpleEntityManager`, `ProductsPage`, `ProductFormPage`, `CategoriesPage`, `SuppliersPage`, `CustomersPage`) connected to `/api/businesses/<id>/{products,categories,suppliers,customers}/` with CSRF tokens, loading/success/error states, search/filters, pagination, read-only stock display, and Admin-only archive confirmation. Added `docs/04-learning-journal/day-10.md`. Backend full suite passes 98 tests; Django system/migration checks pass; frontend `build`, `lint`, and 8 `node --test` unit tests pass.
- **Completed Day 9 authentication-flow journal (2026-12-11):** Expanded `docs/04-learning-journal/day-09.md` with the browser → React → Vite proxy → Django login flow, the separate roles of the session cookie and CSRF token, session restoration on refresh, protected-route behavior, logout, and registration. Cross-checked the explanation against the current frontend and backend implementation; no application code changed.
- **Completed membership-aware navigation checks (2026-12-11):** Added active-business selection for users with multiple memberships and filtered navigation items by the selected membership role. Overview is shared by Admin and Staff; role-specific links are deferred until those frontend pages exist, as requested, and backend permissions remain authoritative. All 22 account tests and 3 navigation unit tests passed; frontend build/lint and mocked browser checks passed. Updated the root/frontend READMEs, architecture/requirements notes, Day 9 journal, and this handoff.
- **Completed protected dashboard and frontend logout (2026-12-11):** Added a route guard that waits for session restoration and redirects signed-out visitors from `/dashboard` to Login. Connected the dashboard Sign out button to the existing CSRF-protected Django logout endpoint; successful logout clears React auth state and redirects, while failures remain visible without claiming success. All 9 focused login/logout tests passed; frontend build/lint and `git diff --check` passed. Mocked browser checks verified signed-out redirect, CSRF header, failure feedback/state preservation, and successful logout/redirect without creating local accounts. Updated the root/frontend READMEs, architecture/requirements notes, Day 9 journal, and this handoff.
- **Completed frontend session restoration (2026-12-11):** Added authenticated `GET /api/accounts/me/` returning safe user data, ordered memberships, and a CSRF token; login and current-session responses share one helper. Added a React auth provider that restores session state at startup and updates it on login, while distinguishing anonymous sessions from API verification failures. All 21 account tests passed; frontend build/lint and OpenAPI schema validation passed. Mocked browser checks verified CSRF login, session lookup after refresh, anonymous-session handling, and visible API-failure feedback without creating local accounts. Updated the auth/API docs, Day 8 limitation, Day 9 journal, and this handoff.
- **Completed frontend login and registration (2026-12-11):** Connected the forms to Django registration and CSRF-protected session login, added field-level API errors/loading/success states, and proxied Vite `/api` requests to Django. Registration returns to Login; login navigates to Dashboard. Frontend build/lint and 12 account tests passed; browser checks covered form outcomes, CSRF header, and Login/Register layout at 1280px, 375px, and 320px with no horizontal overflow. The proxy's read-only CSRF GET returned 200. No local account records were created. Updated frontend/root READMEs, architecture notes, Day 8 journal, and this handoff.
- **Completed responsive dashboard shell (2026-12-11):** Refined the dashboard header, Overview sidebar navigation, and empty state; made the sidebar adapt to mobile without horizontal page overflow. No simulated metrics are shown because the backend has no dashboard-summary endpoint. Build and lint passed; browser checks confirmed the empty state and no overflow at 375px and 320px. Updated frontend/root READMEs, architecture notes, Day 8 journal, and this handoff.
- **Completed React/Vite frontend scaffold and structure (2026-12-11):** Kept the existing Vite starter under `frontend/`, wired React Router, and organized source into `app/`, `pages/`, `layouts/`, `components/`, and `services/`. Added initial login/register/dashboard shells and a reusable API request helper; the later frontend login/registration integration is recorded above. `npm.cmd run build` and `npm.cmd run lint` passed, and browser checks confirmed the redirect, pages, and not-found route render. Updated README, architecture notes, Day 8 journal, and this handoff.
- **Completed API documentation and Day 7 readiness (2026-12-11):** Added `backend/requirements.txt` with the installed backend runtime dependencies and drf-spectacular. Configured schema generation and explicit request/response metadata for custom API views; `/api/schema/` and `/api/docs/` are available. Two focused schema/UI tests pass. Schema generation with `--validate` completed without warnings or errors; its parsed temporary schema contained 13 paths. The full suite passes 88 tests; `manage.py check` and `makemigrations --check --dry-run` pass. Updated README, architecture notes, Day 7 journal, and this memory. Sprint 1 decision: GO for frontend work against implemented/tested APIs, while deferring transaction listing, editing/cancellation, and reports. Database-design notes were left unchanged because this task made no data-model or business-workflow change.
- **Completed focused test-gap pass (2026-12-11):** Started from 82 passing tests. Added coverage for registration required fields/malformed email, Admin access to member-protected operations, invalid purchase/sale prices and product IDs, and order response snapshots. Made Product `quantity_on_hand` read-only through the catalog API and tested rejected create/update attempts so stock cannot bypass the movement ledger. The focused set passed 53 tests; the full suite passes 86. Django and migration checks pass, and no model migration was needed. Updated README, Day 4/6/7 journals, architecture/database notes, and this handoff.
- **Completed Day 6 purchase/sale workflows (2026-12-11):** Added business-scoped `POST /api/businesses/<business_id>/purchases/` and `/sales/` routes. Serializers validate nonempty positive-quantity items and same-business references; sale unit prices are required from clients and stored as snapshots. Atomic services lock affected products by ascending ID, update stock and the movement ledger, and reject oversells after rechecking stock under lock. Eleven focused tests passed at initial implementation, including rollback for both workflows and a PostgreSQL `TransactionTestCase` concurrency case using separate backend connections. The full suite passed 82 tests at that milestone; Django and migration checks passed with no model changes. Added Day 6 documentation and updated current-state docs.
- **Completed Day 7 registration-test coverage (2026-12-11):** Reviewed the existing tests and preserved the then-current 67-test passing baseline. Added four focused API tests for owner-registration success, rejection of client-supplied business/role fields, weak passwords, and duplicate usernames. The focused tests passed; the suite then passed 71 tests, and Django/migration checks passed. Updated the Day 7 journal and README. Transaction tests were pending at that point; see the completed Day 6 workflow entry above.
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

- The frontend is a Vite React app in `frontend/`; `main.jsx` mounts `BrowserRouter` and `AuthProvider`, and `app/App.jsx` defines routes for login, registration, protected dashboard, `/products`, `/products/new`, `/products/:productId/edit`, `/categories`, `/suppliers`, `/customers`, root redirect, and not-found. Login/register use the Django session/account API through Vite's local `/api` proxy; login fetches CSRF before posting credentials, while registration redirects to Login without auto-login. `AuthProvider` restores user and membership state through authenticated `GET /api/accounts/me/`; dashboard logout calls the CSRF-protected session endpoint and clears client state on success. The dashboard selects an active membership when needed, resets page state on business switch (`<Outlet key={activeBusinessId}>`), and filters navigation by role (`Overview`, `Products`, `Categories`, `Suppliers`, `Customers` are shared by Admin and Staff; Admin-only archive controls inside catalog/contact pages are backed by `IsBusinessAdmin`). The dashboard overview still shows an empty state until a backend summary API exists.
- The project has seven business-focused Django apps. `accounts` defines a custom `User` based on `AbstractUser`, plus `Business` and `BusinessMembership`; the membership links users to businesses and stores Admin/Staff roles. `inventory` contains Category/Product models, serializers, business-scoped ViewSets, and `StockMovement`; Product `quantity_on_hand` is read-only through catalog endpoints. `suppliers` and `customers` contain business-scoped models, serializers, and CRUD APIs; `orders` contains Purchase/Sale models, validation, business-scoped creation routes, and atomic stock/ledger services. `drf-spectacular` serves the OpenAPI schema and Swagger UI. Transaction listing, correction, and reporting workflows remain unimplemented. `analytics` and `ai_assistant` remain scaffolds.
- `AUTH_USER_MODEL` is `accounts.User`. The custom User is created in the initial accounts migration. The configured local PostgreSQL database still records the earlier migration history (`auth_user` exists and `accounts_user` does not) and was not reset; use a new empty database to apply the updated initial migration.
- Initial migrations and database constraints cover membership uniqueness/role, business-scoped SKU uniqueness, nonnegative product stock/reorder level, positive transaction quantities, nonnegative transaction-line prices, and the stock-movement source/sign rule. Product cost and selling prices use two-decimal DecimalFields defaulting to 0.00; product quantity is stored and movements link to purchase/sale line items.
- Model `clean()` methods validate some cross-business references, but Django `save()` does not call `full_clean()` automatically. Inventory serializers reject negative product prices, validate category/business consistency using authorized business context, and reject client writes to `quantity_on_hand`; contact and transaction serializers likewise enforce trusted business context. Direct ORM writes bypass serializer/service validation. Category/Product/Supplier/Customer ViewSets apply membership/role checks and business-scoped querysets; supplier/customer lists support name search and archive filtering, and Admin-only `DELETE` archives records. Purchase/sale creation services update product stock and stock movements atomically and protect sales with ordered PostgreSQL row locks. Reports are not implemented.
- Planned stack: React frontend, Django REST Framework backend, PostgreSQL database.
- Planned backend style: modular monolith, organized around business responsibilities.
- Django loads `SECRET_KEY` (required), `DEBUG` (strict `true`/`false`, default `false`), `ALLOWED_HOSTS` (comma-separated), and database settings from environment variables, including `backend/.env`. `backend/.env.example` provides placeholders; the actual local `.env` is ignored by Git. DRF uses Django session authentication; login is CSRF-protected and JWT is not currently used.
- Django's system check passed with environment overrides. Environment parsing was verified for true/false values, comma-separated hosts, invalid `DEBUG`, and a missing `SECRET_KEY`. The configured local PostgreSQL connection passed `check --database default` and a read-only `SELECT 1`, and `showmigrations` shows all migrations applied. The current full backend suite passes 98 tests (including PostgreSQL `ConcurrentSaleTests`), and `spectacular --validate` passes with 14 OpenAPI paths. Five persistent registration tests cover the registration endpoint, including password hashing, successful Admin membership creation, required fields, and malformed email. There is no separate custom-user model test module.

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

The initial model layer is implemented across accounts, inventory, suppliers, customers, and orders. `accounts.User` is the configured custom user; Business and membership models are also assigned to `accounts`. Owner registration and session login/logout are implemented in `accounts`. Category/Product/Supplier/Customer and purchase/sale creation endpoints apply business membership checks. Product stock is read-only through the catalog API; purchase/sale services atomically update transaction rows, stock, and stock movements, and sales recheck availability while holding ordered product row locks. The OpenAPI schema is at `/api/schema/` and Swagger UI is at `/api/docs/`. Transaction listing/correction and reporting are not implemented. Analytics and the later AI assistant remain scaffolds.

## Conceptual data model

Business, User, BusinessMembership, Category, Product, Supplier, Customer, Purchase, PurchaseItem, Sale, SaleItem, and StockMovement.

- A Business has many memberships, products, categories, suppliers, customers, purchases, sales, and stock movements.
- BusinessMembership connects one User to one Business and stores Admin or Staff. Enforce uniqueness for `(business_id, user_id)`.
- Product belongs to one Business and optionally one Category. SKU is unique within a Business.
- Purchase has one or more PurchaseItems; Sale has one or more SaleItems. Each item refers to one Product.
- Any product on a transaction item must belong to the same Business as the transaction.
- A StockMovement belongs to a Business and Product and references exactly one purchase or sale line item. Purchase deltas are positive and sale deltas negative.

The ER diagram is conceptual and does not show every implemented field or constraint. Current quantity is stored on Product alongside the movement ledger; purchase/sale creation services update both atomically.

## Non-negotiable business and security rules

- Scope every business-owned read and write to the authenticated user's membership. Never trust a client-supplied business ID, role, or hidden UI control as authorization.
- Validate all requests on the backend; frontend validation is only for usability.
- Transaction line-item quantities must be positive; stock must never go below zero.
- Purchase/sale header, line items, stock changes, and movements commit together or roll back together.
- Use database concurrency control so simultaneous sales cannot oversell stock.
- Use decimal arithmetic for monetary values.
- Use framework password hashing. Keep credentials and API keys out of source control; do not expose secrets in logs.
- Preserve transaction history. Future correction/cancellation workflows must be separately designed and auditable.

## Verification expectations

Purchase/sale creation has focused tests for business permissions and isolation, normal stock/ledger changes, invalid and empty items, overselling, mid-transaction rollback, and concurrent PostgreSQL sales. The concurrent test uses `TransactionTestCase` and separate connections; the full backend suite currently passes 88 tests. Product catalog tests also confirm stock cannot be changed through product create/update requests. API documentation tests verify schema inclusion of transaction creation routes and Swagger UI access; schema generation and validation pass. Reports/exports and their business restrictions remain future work and must be tested when implemented. Do not claim a feature passes until code and tests actually verify it.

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
- `docs/api-reference.md`: Postman setup and implemented API endpoints reference.
- `docs/01-requirements/problem-statement.md`: problem, users, outcome, and boundaries.
- `docs/01-requirements/functional-requirements.md`: MVP feature boundary, role matrix, FR-01 to FR-26, acceptance checks.
- `docs/01-requirements/non-functional-requirements.md`: quality/security requirements and suggested verification.
- `docs/02-architecture/system-architecture.md`: modular monolith, Mermaid request-flow diagram, current APIs including OpenAPI/Swagger, boundaries, and deployment direction.
- `docs/03-database-design/database-design.md`: initial Django model mapping, conceptual ER diagram, relationships, implemented constraints, limitations, and remaining schema decisions.
- `docs/04-learning-journal/day-01.md`: historical Day 1 planning journal; its statement that no application code existed predates the current app scaffolding.
- `docs/04-learning-journal/day-02.md`: Django project setup and database integration notes.
- `docs/04-learning-journal/day-03.md`: custom User foundation, verification, local database migration caveat, and remaining authentication work.
- `docs/04-learning-journal/day-04.md`: Product pricing fields, serializer validation, migration verification, and the later read-only stock API invariant.
- `docs/04-learning-journal/day-05.md`: Supplier/customer CRUD APIs, trusted business context, relationship overview, and verification.
- `docs/04-learning-journal/day-06.md`: Purchase/sale request flow, atomic stock updates, ordered row locks, oversell prevention, and verified tests.
- `docs/04-learning-journal/day-07.md`: Unit vs. integration tests, registration/permission/order/inventory coverage, OpenAPI/Swagger validation, verified test results, and Sprint 1 readiness decision.
- `docs/04-learning-journal/day-08.md`: React + Vite setup, routing, and auth forms integration.
- `docs/04-learning-journal/day-09.md`: End-to-end session/CSRF authentication flow, session restoration, protected routes, and logout.
- `docs/04-learning-journal/day-10.md`: Controlled React forms/lists for products, categories, suppliers, and customers, and the React → Django → PostgreSQL data flow.

## Working style for AI-assisted sessions

- The project owner is new to coding and wants to learn, not just receive generated code.
- Before a change: inspect relevant files, explain the task in plain language, give a short plan, list files/risks/verification, and wait for approval.
- After approval: make the smallest focused change, follow repository conventions, and do not invent existing code or setup commands.
- Record task progress in this memory at task start and update it again on completion so it stays synchronized with the current code and all project documents.
- Verify the exact change. State clearly what was and was not tested; never describe planned features as implemented.
- Explain important code or documentation decisions after implementation and ask two short learning questions.
- Prefer small vertical slices, concise responses, focused tests, and existing project documentation over repeating large context.