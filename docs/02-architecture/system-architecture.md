# System Architecture

## Architecture style

StockFlow AI will start as a **modular monolith**. The backend is one Django deployment with modules grouped by business responsibility. This keeps local development and deployment manageable while preserving clear boundaries that can be tested independently.

## High-level components

```mermaid
flowchart LR
    user[Business user] --> browser[Web browser]
    browser --> react[React frontend]
    react -->|HTTPS JSON request| api

    subgraph backend["Django REST Framework modular monolith"]
        api[API endpoints] --> auth[Authentication and business membership/role checks]
        auth --> validation[Serializer and request validation]
        validation --> services[Business services]
        services --> modules[Accounts, inventory, transactions, analytics]
        modules --> orm[Django ORM]
    end

    orm -->|Queries and updates| db[(PostgreSQL)]
    db -->|Results| orm
    orm --> modules
    modules --> services
    services --> api
    api -->|JSON response| react
```

- **React frontend:** Renders screens, collects input, and calls the API. It provides usability validation and displays API results; it is not the authority for permissions or inventory rules.
- **Django REST Framework backend:** Authenticates users, enforces role and business access, validates requests, applies business rules, and returns API responses.
- **PostgreSQL database:** Stores users, business records, transactions, and inventory state with relational constraints and transaction support.

The browser is an untrusted client. Every protected read and write is authorized by the backend and scoped to the user's business membership.

## Planned backend modules

The backend may be divided into Django apps such as:

- `accounts`: users, authentication, and roles.
- `businesses`: business records and user membership.
- `inventory`: products, categories, and stock movements.
- `suppliers` and `customers`: business contacts.
- `orders` or `transactions`: purchases, sales, and their line items.
- `analytics`: reports and dashboard summaries.
- `ai_assistant`: later, read-only AI explanations.

These are logical boundaries, not a requirement to create every app before its feature is needed. The final names and ownership should be checked against the data model during implementation.

## Request flow

1. A user interacts with a React screen.
2. The frontend sends an HTTP request to a Django REST Framework endpoint.
3. Authentication identifies the user; backend permissions check the user's role and business access.
4. The serializer validates the request data.
5. A view or service applies business rules and uses the Django ORM.
6. PostgreSQL persists the result. Multi-record purchase and sale operations use a database transaction and appropriate concurrency control.
7. The API returns a response, which the frontend displays.

## Data and trust boundaries

- The browser and its submitted data are untrusted.
- The backend is responsible for validation, authorization, and all inventory decisions.
- Every business-owned query and mutation must be scoped to the authorized business.
- Secrets are supplied through environment-specific configuration and are not embedded in frontend code or committed files.
- The future AI integration is a backend client with limited, authorized context. It is read-only and cannot directly change business records.
- AI-provider calls, Redis/Celery, and Kubernetes are not part of the core MVP request path.

## Deployment direction

During development, the frontend, backend, and database may run as separate local processes. Docker Compose and cloud deployment are planned for later milestones. Redis/Celery and Kubernetes are optional extensions and are not required to establish the MVP architecture.

## Architecture decisions to revisit

- Select the exact authentication and token lifecycle before implementing the API.
- Decide whether the frontend and API share an origin in production; this affects CORS and cookie/token handling.
- Revisit separate deployment or service boundaries only if operational needs justify the extra complexity.
