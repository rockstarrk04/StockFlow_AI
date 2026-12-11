# Non-Functional Requirements

These requirements describe the quality, security, and verification guarantees currently implemented and tested in StockFlow AI.

## Security and Privacy

| ID | Requirement | Implemented Verification |
| --- | --- | --- |
| NFR-01 — Authentication | Protected API operations require a valid Django session. | `accounts.test_login`, `inventory.tests`, `suppliers.tests`, `customers.tests`, `orders.tests`, `analytics.tests`, and `ai_assistant.tests` verify anonymous and expired-session requests are rejected (`403`). |
| NFR-02 — Authorization | The backend enforces role permissions (`IsBusinessMember`, `IsBusinessAdmin`) and business membership on every protected route; UI visibility is convenience only. | Tests verify Staff `403` rejections on `DELETE` archive, `/analytics/*` (including CSV export and forecast), and AI `sales_summary`. |
| NFR-03 — Data isolation | A user cannot read or modify another business's records via URL IDs, query params, or request bodies. | Cross-business tests across inventory, suppliers, customers, orders, analytics, and AI assistant confirm `403`/`404`/`400` rejections and zero cross-tenant leakage in prompts or responses. |
| NFR-04 — Secret handling | Passwords use Django password hashing. `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DB_*`, `GEMINI_API_KEY`, `GEMINI_MODEL`, and AI rate/timeout settings are read from `backend/.env` or process env; `.env` is ignored by Git and `.env.example` contains placeholders only. | Registration tests verify hashed passwords; AI tests verify `GEMINI_API_KEY` is sent only in the server header (`x-goog-api-key`) and never exposed in URLs or error responses. |
| NFR-05 — Input validation | Serializers and query parsers validate all inputs and return structured `400` errors without exposing tracebacks or secrets. | Tests cover invalid emails, weak passwords, unexpected/read-only fields, non-object JSON payloads, duplicate SKUs, negative prices/reorder levels, invalid dates/integers, and blank/oversized AI questions. |
| NFR-06 — AI data access & rate limiting | The AI assistant receives only minimum authorized summaries for the user's business and role, is strictly read-only, and is rate-limited via `ScopedRateThrottle`. | `ai_assistant.tests` verifies cross-business isolation, Staff financial data omission, `429` throttling, `503`/`502` safe error handling, and unchanged `Product` / `StockMovement` state. |

## Data Integrity and Reliability

| ID | Requirement | Implemented Verification |
| --- | --- | --- |
| NFR-07 — Inventory integrity | Sales cannot leave a product with negative stock (`quantity_on_hand >= 0` constraint + locked recheck). | `orders.tests` verifies insufficient-stock rejection across single and duplicate product lines. |
| NFR-08 — Atomic operations | Registration, purchases, and sales commit or roll back all related writes together via `transaction.atomic()`. | `orders.tests` injects mid-transaction failures in both `create_purchase` and `create_sale` and verifies full rollback. |
| NFR-09 — Concurrency | Simultaneous sales lock affected product rows in ascending ID order (`select_for_update()`) so stock cannot be oversold. | `ConcurrentSaleTests` in `orders.tests` executes concurrent PostgreSQL transactions across separate connections and verifies only one succeeds for the last unit. |
| NFR-10 — Traceability | Every purchase and sale line item writes a corresponding `StockMovement` with enforced source/sign DB constraints. | `orders.tests` checks positive purchase deltas, negative sale deltas, and historical cost/price snapshots. |
| NFR-11 — Referential integrity | Cross-business references are rejected by serializers/services, and historical references use `PROTECT`. | Tests verify cross-business category, supplier, customer, and product rejections. |

## Usability and Compatibility

| ID | Requirement | Implemented Verification |
| --- | --- | --- |
| NFR-12 — Responsive UI | Forms, navigation, tables, charts, and dialogs adapt cleanly across desktop and mobile viewports using responsive CSS grids and scrollable table wrappers. | Checked in `index.css` (`@media (max-width: 960px)` and `(max-width: 700px)`); Login/Register layouts checked at 1280px, 375px, and 320px in Day 8–9 verification. |
| NFR-13 — Feedback | API-driven screens render loading, empty, success, and field/form error states via `StatusBanner` and `FormField`. | Implemented across auth, catalog, contacts, orders, dashboard, reports, forecast, and assistant pages. |
| NFR-14 — API consistency | OpenAPI 3 schema (`/api/schema/`) and Swagger UI (`/api/docs/`) match all 23 implemented endpoints. | `manage.py spectacular --validate` passes with 0 errors/warnings and `orders.test_api_docs` passes. |

## Maintainability and Verification

| ID | Requirement | Implemented Verification |
| --- | --- | --- |
| NFR-15 — Modular structure | Backend is organized as seven focused Django apps inside one deployable project; frontend separates `app/`, `layouts/`, `pages/`, `components/`, `services/`, and `utils/`. | Verified in `backend/` and `frontend/src/` directory layout. |
| NFR-16 — Automated tests | Automated tests cover auth, permissions, isolation, catalog/contact CRUD, atomic orders, concurrency, analytics/CSV, forecasting, AI assistant, and frontend helpers. | Backend suite passes **117 tests** on PostgreSQL; frontend `npm.cmd test` passes **13 unit tests**, alongside `npm.cmd run build` and `npm.cmd run lint`. |
| NFR-17 — Documentation | READMEs, requirements, architecture, database design, API reference, memory handoff, and learning journals (`day-01.md`–`day-14.md`) match implemented behavior. | Maintained in `README.md`, `frontend/README.md`, `docs/`, and `memory.md`. |
