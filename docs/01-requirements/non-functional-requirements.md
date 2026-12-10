# Non-Functional Requirements

These requirements describe qualities and constraints for StockFlow AI. Each includes a suggested way to verify it. Some overlap with functional requirements: the functional requirement states the behavior, while the non-functional requirement states a quality or guarantee the behavior must preserve.

## Security and privacy

| ID | Requirement | How to verify |
| --- | --- | --- |
| NFR-01 — Authentication | Protected API operations require valid authentication. | Call a protected endpoint without credentials and verify the request is rejected; repeat with valid credentials and verify access follows the user's role. |
| NFR-02 — Authorization | The backend checks role permissions and business ownership for every protected resource. UI visibility alone is not authorization. | Send requests directly to the API for actions disallowed to each role and verify they are rejected without changing data. |
| NFR-03 — Data isolation | A user cannot read or modify another business's records by changing an identifier, query parameter, or request body. | Attempt cross-business reads and writes for representative resources; verify no unauthorized data is returned or changed. |
| NFR-04 — Secret handling | Passwords use framework-supported password hashing. API keys, passwords, and database credentials are not committed to source control. Django's secret key, debug mode, allowed hosts, and database settings are supplied through environment-specific configuration. | Inspect stored password representation and repository changes; verify secrets are provided through local or deployment configuration, a nonblank secret key is required, and the committed environment template contains placeholders only. |
| NFR-05 — Input validation | The API validates input and returns useful errors without exposing sensitive implementation details. | Submit invalid and malformed values; verify a client error is returned, data is unchanged, and the response does not expose a traceback or secret. |
| NFR-06 — AI data access | Any later AI integration receives only the minimum business data authorized for the user. AI output is advisory and cannot directly change stock. | When implemented, test cross-business requests and verify assistant operations do not mutate inventory or other business records. |

## Data integrity and reliability

| ID | Requirement | How to verify |
| --- | --- | --- |
| NFR-07 — Inventory integrity | A sale cannot leave a product with negative stock. | Test sales at the available quantity and above it; verify stock never becomes negative. |
| NFR-08 — Atomic operations | A purchase or sale and its line items, stock changes, and stock movements are committed together or rolled back together. | Force a failure during transaction processing and verify that none of its related changes remain. |
| NFR-09 — Concurrency | Concurrent sales of the same stock cannot oversell the available quantity. | Run concurrent sale requests against the same starting stock in PostgreSQL; verify accepted quantities do not exceed stock and final stock is correct. |
| NFR-10 — Traceability | Every purchase- or sale-driven stock change is represented in movement history. | Compare transaction line items with the resulting stock movements and quantity changes. |
| NFR-11 — Referential integrity | Relationships between businesses, users, products, and transactions remain valid and business-consistent. | Attempt invalid references, including a transaction item using another business's product; verify the write is rejected. |

## Usability and compatibility

| ID | Requirement | How to verify |
| --- | --- | --- |
| NFR-12 — Responsive UI | Core workflows are usable on supported desktop and mobile screen sizes. | Check the primary workflows at the desktop and mobile viewport sizes selected for the frontend; verify content and controls remain usable without unintended horizontal overflow. |
| NFR-13 — Feedback | API-driven screens show appropriate loading, success, empty, and error states. | Exercise slow, successful, empty, and failed API responses and verify each state is understandable and recoverable. |
| NFR-14 — API consistency | API responses and validation errors follow documented, predictable patterns. | Compare representative success and failure responses with the API documentation and verify clients can distinguish them consistently. |

## Maintainability and verification

| ID | Requirement | How to verify |
| --- | --- | --- |
| NFR-15 — Modular structure | Backend code is organized by business responsibility and remains a single deployable application for the MVP. | Review the Django app boundaries and verify the MVP can be run and deployed as one backend application. |
| NFR-16 — Automated tests | Tests cover authentication, role permissions, business-data isolation, inventory changes, insufficient stock, and transaction rollback. | Run the backend test suite and verify these critical scenarios have automated coverage. |
| NFR-17 — Documentation | Setup, API behavior, architecture, and learning notes reflect implemented behavior. | Review documentation against the current code and update it when behavior changes. |
| NFR-18 — Observability | Operational errors are recorded without logging credentials or unnecessary sensitive business data. | Exercise representative failures, inspect application logs, and verify useful diagnostic context is present without secrets or sensitive payloads. |

## Initial performance and availability expectations

The MVP is intended for a small-business demonstration and does not yet have numeric response-time, capacity, or availability targets. These targets are intentionally deferred until expected usage and the deployment environment are known; do not treat the absence of a target as a tested performance guarantee.
