# Problem Statement

## Project Summary

StockFlow AI is an inventory and business operations platform for small businesses. It gives authorized business owners and staff a central web application to manage products, categories, suppliers, and customers, record purchases and sales, maintain traceable stock balances, review analytics and demand forecasts, and query a read-only AI Business Assistant.

## Problem

Small businesses often track products, purchases, and sales in disconnected spreadsheets or manual logs. That makes it hard to keep stock counts current, spot low-stock items early, prevent overselling, and trace why stock levels changed.

## Target Users

- **Business owner or operations manager (Admin):** Registers the business, manages catalog and contact records (including archiving), processes purchases and sales, reviews analytics dashboards, reports, CSV exports, and demand forecasts, and queries all AI assistant modes.
- **Inventory, purchasing, or sales staff (Staff):** Creates and updates products, categories, suppliers, and customers, records and views purchases and sales, and uses the AI assistant for operational low-stock and forecast explanations (without access to Admin-only archiving, financial dashboards, reports, or sales revenue summaries).

Customers and suppliers are business records managed within the application, not user login roles. A user's role belongs to their `BusinessMembership` for each business, so one user can belong to multiple businesses with different roles.

## Implemented Solution

StockFlow AI is implemented with a **React** frontend, a **Django REST Framework** API backend, and a **PostgreSQL** database:
- Business-scoped REST APIs enforce authentication, membership, role checks, and request validation on the server.
- Purchases and sales run inside atomic database transactions that lock affected product rows and keep `Product.quantity_on_hand` synchronized with `StockMovement` history.
- Admin analytics endpoints aggregate inventory valuation, sales trends, and moving-average demand forecasts directly from PostgreSQL.
- The AI Business Assistant grounds Google Gemini responses on trimmed, authorized backend data and cannot mutate inventory or transactions.

## Scope and Boundaries

The current implementation covers small-business inventory operations, transaction recording/history, Admin analytics/CSV reporting, moving-average demand forecasting, and read-only AI explanations. Accounting, payment processing, and e-commerce storefront functionality are outside the project scope.

## Verified Criteria

- Owner registration creates a User, Business, and Admin membership atomically; session login/logout and session restoration use Django sessions with CSRF protection.
- Catalog, contact, and transaction endpoints isolate data by business membership and enforce Admin vs. Staff permissions.
- Purchases and sales update stock and movement history atomically, and concurrent PostgreSQL sales cannot oversell available stock.
- Admin dashboard analytics, reports, CSV exports, moving-average forecasting, and role-scoped AI assistant behaviors are covered by automated backend and frontend tests.
