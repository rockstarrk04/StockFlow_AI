# Functional Requirements

This document records the functional requirements currently implemented across the StockFlow AI backend and React frontend.

## User and Access Management

| ID | Requirement | Status |
| --- | --- | --- |
| FR-01 | An owner can create a user account, business, and initial Admin membership via `POST /api/accounts/register/`, sign in via CSRF-protected session login, and restore session state via `GET /api/accounts/me/`. | Implemented |
| FR-02 | Each user's role (`admin` or `staff`) is assigned per `BusinessMembership`; the backend enforces `IsBusinessMember` and `IsBusinessAdmin` on every protected endpoint. | Implemented |
| FR-03 | A user can access only businesses and records for which they hold membership and permission. | Implemented |
| FR-04 | An authenticated user can sign out via CSRF-protected `POST /api/accounts/logout/`; the server invalidates the current session. | Implemented |

## Implemented Role Permissions

Roles apply within a business membership, not globally to a user.

| Action | Admin | Staff |
| --- | --- | --- |
| View, create, and update products, categories, suppliers, and customers | Yes | Yes |
| Archive products, categories, suppliers, and customers (`DELETE`) | Yes | No (`403`) |
| Record purchases and sales (`POST`) and view purchase/sale list & detail (`GET`) | Yes | Yes |
| Edit, cancel, or delete recorded purchases and sales | No (`405`) | No (`405`) |
| View analytics dashboard, reports, CSV exports, and demand forecast | Yes | No (`403`) |
| Query AI Business Assistant for low-stock and forecast explanations | Yes | Yes |
| Query AI Business Assistant for sales revenue summaries (`sales_summary`) | Yes | No (`403`) |

## Inventory Records

| ID | Requirement | Status |
| --- | --- | --- |
| FR-05 | Admin and Staff can create, view, and update categories; only Admin can archive them (`is_archived = true`). Permanent deletion is not supported. | Implemented |
| FR-06 | Admin and Staff can create, view, and update products; only Admin can archive them. Permanent deletion is not supported. | Implemented |
| FR-07 | A product belongs to one business, may reference an active category from that business, and has a SKU unique within that business. | Implemented |
| FR-08 | Users can search, filter (`category`, `is_archived`), and paginate (`page`, `page_size`) products within their authorized business. | Implemented |
| FR-09 | A product stores nonnegative `cost_price`, `selling_price`, `reorder_level`, and read-only `quantity_on_hand` (`>= 0`). | Implemented |

## Suppliers and Customers

| ID | Requirement | Status |
| --- | --- | --- |
| FR-10 | Admin and Staff can create, view, and update suppliers within their business; only Admin can archive them. | Implemented |
| FR-11 | Admin and Staff can create, view, and update customers within their business; only Admin can archive them. | Implemented |
| FR-12 | Supplier and customer records support name search, archive filtering, pagination, and strict business isolation. | Implemented |

## Purchases, Sales, and Inventory

| ID | Requirement | Status |
| --- | --- | --- |
| FR-13 | Admin and Staff can record multi-item purchases with positive quantities and required nonnegative `unit_cost` snapshots per item. | Implemented |
| FR-14 | Recording a purchase increases affected product quantities and creates positive `StockMovement` records. | Implemented |
| FR-15 | Admin and Staff can record multi-item sales with positive quantities and required client-submitted `unit_price` snapshots per item. | Implemented |
| FR-16 | Recording a sale decreases affected product quantities and creates negative `StockMovement` records. | Implemented |
| FR-17 | A sale requesting more than available stock (including duplicate product lines and concurrent PostgreSQL requests) is rejected without changing stock. | Implemented |
| FR-18 | A purchase or sale and its line items, stock changes, and stock movements commit or roll back atomically inside `transaction.atomic()`. | Implemented |
| FR-19 | Admin and Staff can list, search, paginate, and view historical purchase and sale transactions and line-item snapshots for their authorized business. | Implemented |

## Dashboard, Reporting, Forecasting, and AI Assistant

| ID | Requirement | Status |
| --- | --- | --- |
| FR-20 | An Admin can view the analytics dashboard (`total_products`, `total_stock_value`, `low_stock_count`, `total_sales_revenue`, charts, top-selling products, and low-stock watchlist). | Implemented |
| FR-21 | An Admin can view inventory and sales reports with filters and download CSV exports with formula-injection escaping. | Implemented |
| FR-22 | An Admin can view read-only moving-average demand forecasts comparing estimated demand with current stock, stockout risk (`high`, `medium`, `low`), and recommended reorder quantities. | Implemented |
| FR-23 | Business members can query the read-only AI Business Assistant; Admins receive sales/valuation/low-stock/forecast context while Staff receive operational low-stock/forecast explanations without financial totals. | Implemented |

## Implemented Frontend and Backend Details

- **Authentication & session flow:** `POST /api/accounts/register/` creates User, Business, and Admin membership atomically without issuing a token or session. `GET`/`POST /api/accounts/login/` establishes a CSRF-protected Django session, `GET /api/accounts/me/` restores in-memory React auth state on refresh, and `POST /api/accounts/logout/` invalidates the current session.
- **Dashboard & role-based navigation:** `/dashboard` redirects unauthenticated visitors to `/login`. For users with multiple memberships, the header selects the active business, resets page state (`<Outlet key={activeBusinessId}>`), and filters sidebar links by role (`Reports` and `Forecast` are Admin-only; Staff see a non-metric workspace card on `/dashboard`).
- **Catalog, contacts, and order UI:** React provides controlled/dynamic screens for `/products`, `/products/new`, `/products/:productId/edit`, `/categories`, `/suppliers`, `/customers`, `/purchases`, `/purchases/new`, `/purchases/:purchaseId`, `/sales`, `/sales/new`, `/sales/:saleId`, `/reports`, `/forecast`, and `/assistant`.

## Verified Acceptance Checks

- Owner registration creates one User, one Business, and one Admin membership (`201`) and rejects invalid input, duplicate usernames, or client-supplied `role`/`business_id` (`400`) without partial writes.
- Session login sets `sessionid`, rejects invalid/inactive accounts with generic `401`, and enforces CSRF protection; logout clears the session (`204`).
- Unauthenticated, outsider, and cross-business requests to business-scoped endpoints are rejected (`403`/`404`).
- Staff members cannot archive records (`DELETE` -> `403`), access `/analytics/*` or CSV exports (`403`), or request `sales_summary` in `/ai-assistant/chat/` (`403`).
- Catalog endpoints reject negative prices/reorder levels, duplicate SKUs within a business, archived categories, and client writes to `quantity_on_hand`.
- Purchases increase stock and record positive movements; oversold or mid-transaction failing sales/purchases roll back completely; concurrent PostgreSQL sales cannot oversell the last unit.
- CSV exports escape leading formula characters (`=`, `+`, `-`, `@`, `\t`, `\r`).
- Demand forecasting and AI assistant endpoints never mutate `Product` stock or `StockMovement` rows, validate inputs, enforce rate limits (`429`), and handle missing keys (`503`) or provider errors (`502`).
