# Functional Requirements

## User and access management

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-01 | A user can create an account through the supported registration flow, sign in, and receive an authenticated session. | MVP |
| FR-02 | Each user's role is assigned through their business membership; the backend enforces the Admin or Staff permissions defined below. | MVP |
| FR-03 | A user can access only businesses and records for which they have membership and permission. | MVP |
| FR-04 | An authenticated user can sign out; the selected token strategy invalidates or expires the applicable credentials as designed. | MVP |

## MVP feature boundary

The MVP is the smallest complete version that supports a small business's core inventory workflow. It includes:

| Feature area | Included MVP capabilities | Requirements |
| --- | --- | --- |
| Accounts and business access | Owner signup creates the first business and Admin membership; Admins can add members, assign Admin or Staff roles, and manage supported business settings; access is scoped to the user's business membership. | FR-01 to FR-04, FR-24 to FR-26 |
| Inventory and contacts | Manage products, categories, suppliers, and customers; search and filter products; archive records as permitted by role. | FR-05 to FR-12 |
| Purchases and sales | Record multi-item transactions; update stock and movement history atomically; reject sales that exceed available stock. | FR-13 to FR-19 |
| Basic business insights | Admin dashboard, basic inventory and sales reports, and CSV export. | FR-20 to FR-21 |

The MVP is not complete until its critical authorization, data-isolation, and inventory-integrity acceptance checks pass.

### Not included in the core MVP

- Demand forecasting and the AI business assistant; these remain later features (FR-22 to FR-23).
- Accounting, payment processing, and e-commerce capabilities.
- Celery-based notifications and Kubernetes deployment.

Docker, CI/CD, and a deployment demonstration are later delivery milestones. They support reproducibility and portfolio readiness but are not prerequisites for completing the core inventory workflow.

### MVP role permissions

Roles apply within a business membership, not globally to a user.

| Action | Admin | Staff |
| --- | --- | --- |
| View, create, and update products, categories, suppliers, and customers | Yes | Yes |
| Archive products, categories, suppliers, and customers | Yes | No |
| Record purchases and sales | Yes | Yes |
| View stock levels and purchase, sales, and stock movement history | Yes | Yes |
| View the business dashboard, reports, and report exports | Yes | No |
| Manage business members and assign their business roles | Yes | No |
| Manage business settings | Yes | No |
| Edit or cancel recorded purchases and sales | No in MVP | No in MVP |
| Permanently delete records | No in MVP | No in MVP |

Historical transactions are retained in the MVP. Transaction correction, cancellation, and permanent deletion policies are outside the initial scope and require a separately defined workflow.

## Inventory records

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-05 | Admin and Staff can create, view, and update categories; only Admin can archive them. Permanent deletion is not supported in the MVP. | MVP |
| FR-06 | Admin and Staff can create, view, and update products; only Admin can archive them. Permanent deletion is not supported in the MVP. | MVP |
| FR-07 | A product belongs to one business, may be associated with a category from that business, and has a SKU unique within that business. | MVP |
| FR-08 | Users can search, filter, and paginate only the products they are authorized to access. | MVP |
| FR-09 | A product records its current quantity and reorder level; stock quantity cannot be negative. | MVP |

## Suppliers and customers

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-10 | Admin and Staff can create, view, and update suppliers associated with their business; only Admin can archive them. | MVP |
| FR-11 | Admin and Staff can create, view, and update customers associated with their business; only Admin can archive them. | MVP |
| FR-12 | Supplier and customer records are validated and isolated by business. | MVP |

## Purchases, sales, and inventory

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-13 | An Admin or Staff user can record a purchase containing one or more products with valid positive quantities. | MVP |
| FR-14 | Recording a purchase increases the affected product quantities and records stock movements. | MVP |
| FR-15 | An Admin or Staff user can record a sale containing one or more products with valid positive quantities. | MVP |
| FR-16 | Recording a sale decreases the affected product quantities and records stock movements. | MVP |
| FR-17 | A sale that requests more than the available stock is rejected without changing stock. | MVP |
| FR-18 | A purchase or sale and its line items, stock changes, and stock movements are saved together or rolled back together. | MVP |
| FR-19 | Admin and Staff users can view purchase, sale, and stock movement history for their authorized business. | MVP |

## Dashboard and reporting

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-20 | An Admin can view a dashboard with basic product, stock, and sales summaries for their business. | MVP |
| FR-21 | An Admin can view basic inventory and sales reports and export authorized report data as CSV. | MVP |

## Later features

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-22 | The system can estimate demand from historical sales and compare the estimate with current stock. | Later |
| FR-23 | The AI assistant can explain authorized business summaries and recommendations, but cannot directly modify inventory. | Later |

## Business administration

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-24 | An Admin can add or remove business members and assign each member an Admin or Staff role for that business. | MVP |
| FR-25 | An Admin can view and update the business profile/settings fields supported by the MVP; Staff cannot manage members, roles, or business settings. | MVP |
| FR-26 | A business owner can register a business and becomes its initial Admin; other users gain access only after an Admin adds them to that business. | MVP |

## Core acceptance checks

- An unauthenticated request to a protected operation is rejected.
- A Staff user cannot assign roles, manage business settings, archive records, or access Admin-only reports.
- A user cannot read or change another business's records by changing an object ID or request data.
- A successful purchase increases stock and creates its purchase items and stock movements.
- An insufficient-stock sale is rejected, leaving the sale, line items, stock, and stock movements unchanged.
- If a purchase or sale fails partway through, none of its related database changes remain committed.
- Admin report exports contain only data for the Admin's authorized business.

## Notes and decisions to confirm

- Define archive behavior for records referenced by transactions; permanent deletion is not supported in the MVP.
- Define which business profile/settings fields are editable before implementing the settings screen or API.
- Define the reporting period and currency behavior before implementing financial summaries.
- Treat all client-side validation as a usability aid; the API must enforce the same business rules.
