# StockFlow AI - Project Memory

This file is a concise handoff for future project sessions. Detailed requirements and diagrams remain the source of truth; update this summary when an approved decision changes.

## Current task

- **Completed:** Created initial Django models and migrations for StockFlow's business, membership, inventory, contacts, purchases, sales, and stock movements. Added focused model tests and updated the README, architecture overview, database design, and this handoff. Those focused tests used in-memory SQLite. A later local connection check confirmed PostgreSQL connectivity, but the PostgreSQL-backed model test suite remains unrun.
- **Completed:** Verified the configured local PostgreSQL connection using Django's `check --database default` and a read-only `SELECT 1`. Documented the repeatable check in the README; this does not verify a complete local application run or PostgreSQL-backed model tests.
- **Previously completed:** Configured Django's secret key, debug flag, allowed hosts, and existing database settings through environment configuration; documented setup/security behavior and verified parsing plus Django's system check.
- **Ongoing practice:** At task start, record the work in progress here. At completion, update this handoff with verified code/doc changes, checks, and remaining work. Keep it consistent with every project document, but use the detailed documents as the source of truth rather than duplicating them.

## Current state

- The project has seven business-focused Django apps. Initial models exist in `accounts` (`Business`, `BusinessMembership` linked to Django's built-in User), `inventory` (`Category`, `Product`, `StockMovement`), `suppliers`, `customers`, and `orders` (`Purchase`, `PurchaseItem`, `Sale`, `SaleItem`). `analytics` and `ai_assistant` remain scaffolds.
- Initial migrations and database constraints cover membership uniqueness/role, business-scoped SKU uniqueness, nonnegative product stock/reorder level, positive transaction quantities, nonnegative prices, and the stock-movement source/sign rule. Product quantity is stored and movements link to purchase/sale line items.
- Model `clean()` methods validate cross-business references, but Django `save()` does not call `full_clean()` automatically. Future API/service code must invoke validation or provide equivalent enforcement. Transaction workflows, atomic stock synchronization, authorization, APIs, and reports are not implemented.
- Planned stack: React frontend, Django REST Framework backend, PostgreSQL database.
- Planned backend style: modular monolith, organized around business responsibilities.
- Django loads `SECRET_KEY` (required), `DEBUG` (strict `true`/`false`, default `false`), `ALLOWED_HOSTS` (comma-separated), and database settings from environment variables, including `backend/.env`. `backend/.env.example` provides placeholders; the actual local `.env` is ignored by Git.
- Django's system check passed with environment overrides. Environment parsing was verified for true/false values, comma-separated hosts, invalid `DEBUG`, and a missing `SECRET_KEY`. The configured local PostgreSQL connection passed `check --database default` and a read-only `SELECT 1`; a complete local run workflow and PostgreSQL-backed model test suite have not been verified.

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

The initial model layer is implemented across accounts, inventory, suppliers, customers, and orders. Business and membership models are assigned to `accounts`; analytics and the later AI assistant remain scaffolds. APIs and business workflows are not implemented.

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
- Authentication/token strategy and production frontend/API origin arrangement.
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
- `docs/02-architecture/system-architecture.md`: modular monolith, Mermaid request-flow diagram, boundaries, and deployment direction.
- `docs/03-database-design/database-design.md`: initial Django model mapping, conceptual ER diagram, relationships, implemented constraints, limitations, and remaining schema decisions.
- `docs/04-learning-journal/day-01.md`: historical Day 1 planning journal; its statement that no application code existed predates the current app scaffolding.

## Working style for AI-assisted sessions

- The project owner is new to coding and wants to learn, not just receive generated code.
- Before a change: inspect relevant files, explain the task in plain language, give a short plan, list files/risks/verification, and wait for approval.
- After approval: make the smallest focused change, follow repository conventions, and do not invent existing code or setup commands.
- Record task progress in this memory at task start and update it again on completion so it stays synchronized with the current code and all project documents.
- Verify the exact change. State clearly what was and was not tested; never describe planned features as implemented.
- Explain important code or documentation decisions after implementation and ask two short learning questions.
- Prefer small vertical slices, concise responses, focused tests, and existing project documentation over repeating large context.