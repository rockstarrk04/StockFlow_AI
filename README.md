# StockFlow AI

StockFlow AI is a planned inventory and business operations platform for small businesses. It aims to help business owners and staff manage products, record purchases and sales, track stock changes, and review basic business reports.

## Status

**Backend scaffolding phase.** A Django project and the `accounts`, `inventory`, `suppliers`, `customers`, `orders`, `analytics`, and `ai_assistant` apps are in place. The features below describe the intended MVP; they are not yet implemented.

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

## Getting started

The Django project and app scaffolds exist, but local setup and database configuration have not been verified. There are no verified run or installation commands yet; local setup instructions will be added as the backend, frontend, and database configuration are implemented.

Never commit passwords, database credentials, API keys, or other secrets to this repository.
