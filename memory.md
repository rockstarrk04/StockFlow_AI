# StockFlow AI - Project Memory

This file is a concise handoff for future project sessions. Detailed requirements and diagrams remain the source of truth; update this summary when an approved decision changes.

## Current task

- **Completed:** Cross-checked the README and all six project documents; aligned this handoff with the current app scaffolding and verified Django system check.
- **Ongoing practice:** At task start, record the work in progress here. At completion, update this handoff with verified code/doc changes, checks, and remaining work. Keep it consistent with every project document, but use the detailed documents as the source of truth rather than duplicating them.

## Current state

- The project has Django project scaffolding and seven empty business-focused apps (`accounts`, `inventory`, `suppliers`, `customers`, `orders`, `analytics`, `ai_assistant`). Their business features are not yet implemented.
- Planned stack: React frontend, Django REST Framework backend, PostgreSQL database.
- Planned backend style: modular monolith, organized around business responsibilities.
- The Django system check (`manage.py check`) has passed. PostgreSQL connectivity, application features, and the local development workflow have not been verified; no verified run instructions exist yet.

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

Scaffolded Django responsibilities: accounts, inventory, suppliers, customers, orders, analytics, and the later AI assistant. Business/membership ownership remains undecided. The apps currently contain only Django scaffold files; business features are not implemented.

## Conceptual data model

Business, User, BusinessMembership, Category, Product, Supplier, Customer, Purchase, PurchaseItem, Sale, SaleItem, and StockMovement.

- A Business has many memberships, products, categories, suppliers, customers, purchases, sales, and stock movements.
- BusinessMembership connects one User to one Business and stores Admin or Staff. Enforce uniqueness for `(business_id, user_id)`.
- Product belongs to one Business and optionally one Category. SKU is unique within a Business.
- Purchase has one or more PurchaseItems; Sale has one or more SaleItems. Each item refers to one Product.
- Any product on a transaction item must belong to the same Business as the transaction.
- A StockMovement belongs to a Business and Product and must be attributable to its purchase or sale source. The exact source-link schema is undecided.

The ER diagram is conceptual, not an implemented schema. The stock strategy is also open: current quantity may be stored on Product and updated atomically with movements, or derived from the movement ledger.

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
- Exact database representation linking a StockMovement to its purchase/sale item.
- Whether stock is stored directly or derived from the ledger.
- Supported responsive viewport sizes and numeric performance/availability targets. Performance targets are intentionally deferred until expected usage and deployment are known.

Do not silently resolve these during coding. Raise a concise decision request when one blocks the current task.

## Documentation map

- `README.md`: newcomer overview, current status, MVP, stack, and links.
- `docs/01-requirements/problem-statement.md`: problem, users, outcome, and boundaries.
- `docs/01-requirements/functional-requirements.md`: MVP feature boundary, role matrix, FR-01 to FR-26, acceptance checks.
- `docs/01-requirements/non-functional-requirements.md`: quality/security requirements and suggested verification.
- `docs/02-architecture/system-architecture.md`: modular monolith, Mermaid request-flow diagram, boundaries, and deployment direction.
- `docs/03-database-design/database-design.md`: conceptual entities, Mermaid ER diagram, relationships, invariants, and open schema decisions.
- `docs/04-learning-journal/day-01.md`: historical Day 1 planning journal; its statement that no application code existed predates the current app scaffolding.

## Working style for AI-assisted sessions

- The project owner is new to coding and wants to learn, not just receive generated code.
- Before a change: inspect relevant files, explain the task in plain language, give a short plan, list files/risks/verification, and wait for approval.
- After approval: make the smallest focused change, follow repository conventions, and do not invent existing code or setup commands.
- Record task progress in this memory at task start and update it again on completion so it stays synchronized with the current code and all project documents.
- Verify the exact change. State clearly what was and was not tested; never describe planned features as implemented.
- Explain important code or documentation decisions after implementation and ask two short learning questions.
- Prefer small vertical slices, concise responses, focused tests, and existing project documentation over repeating large context.