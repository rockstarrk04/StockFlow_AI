# Functional Requirements

## User and access management

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-01 | A user can create an account through the supported registration flow, sign in, and receive an authenticated session. | MVP |
| FR-02 | Each user's role is assigned through their business membership; the backend enforces the Admin or Staff permissions defined below. | MVP |
| FR-03 | A user can access only businesses and records for which they have membership and permission. | MVP |
| FR-04 | An authenticated user can sign out; the server invalidates the user's session. | MVP |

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
| FR-09 | A product records nonnegative cost and selling prices, its current quantity, and reorder level; stock quantity cannot be negative. | MVP |

## Suppliers and customers

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-10 | Admin and Staff can create, view, and update suppliers associated with their business; only Admin can archive them. | MVP |
| FR-11 | Admin and Staff can create, view, and update customers associated with their business; only Admin can archive them. | MVP |
| FR-12 | Supplier and customer records are validated and isolated by business. | MVP |

## Purchases, sales, and inventory

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-13 | An Admin or Staff user can record a purchase containing one or more products with valid positive quantities and a required unit cost per item, stored as a historical snapshot. | MVP |
| FR-14 | Recording a purchase increases the affected product quantities and records stock movements. | MVP |
| FR-15 | An Admin or Staff user can record a sale containing one or more products with valid positive quantities and a required actual unit price per item, stored as a historical snapshot rather than defaulted from the product catalog price. | MVP |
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

The implemented owner-registration endpoint is `POST /api/accounts/register/`. It accepts `username`, `password`, `business_name`, and optional `email`; the server creates the User, Business, and initial Admin membership atomically. Clients cannot choose the role or business ID. A successful response is `201 Created` and contains safe user, business, and role details without the password or an authentication token.

Session login uses `GET /api/accounts/login/` to obtain a CSRF token and cookie, then `POST /api/accounts/login/` with `username`, `password`, and the `X-CSRFToken` header. Valid credentials establish a Django session and return safe user and business-membership details. Invalid credentials return a generic `401 Unauthorized`; missing or invalid CSRF protection is rejected. JWT is not used by this login flow.

An authenticated `GET /api/accounts/me/` verifies the current session and returns the signed-in user's safe details, business memberships, and a CSRF token. The frontend calls it on startup to restore in-memory auth state after a page refresh; it does not persist credentials in local storage.

Logout uses authenticated, CSRF-protected `POST /api/accounts/logout/`. It invalidates the current Django session and returns `204 No Content`; other sessions are unaffected.

The frontend protects `/dashboard` while session state is loading and redirects visitors without an authenticated user to Login. The dashboard Sign out action posts to the logout endpoint with the current CSRF token; after success it clears in-memory auth state and returns to Login. A failed logout is reported without showing a false success.

For users with multiple business memberships, the dashboard allows selection of an active business and filters navigation entries by that membership's `admin` or `staff` role. Navigation visibility is not authorization: backend permission checks (`IsBusinessAdmin` / `IsBusinessMember`) continue to enforce access. Admins see analytics KPIs, Recharts visualizations, the Admin-only `/reports` view (with CSV export), the Admin-only `/forecast` moving-average demand forecast (`FR-22`, advisory only without mutating stock), and the `/assistant` AI Business Assistant (`FR-23`, including sales summaries), while Staff see workspace quick actions and role-scoped `/assistant` low-stock/forecast explanations without restricted financial metrics.

## Core acceptance checks

- A valid owner-registration request creates one User, one Business, and one Admin membership and returns `201 Created`; invalid input returns `400 Bad Request` without creating partial records.
- A valid session-login request establishes a Django session; invalid credentials produce the same generic `401 Unauthorized` response for unknown users and incorrect passwords, and requests without valid CSRF protection are rejected.
- A valid logout request clears the current session and returns `204 No Content`; unauthenticated or CSRF-invalid requests are rejected.
- A signed-out visitor cannot render the dashboard; a successful dashboard logout clears frontend auth state and returns to Login.
- Navigation filtering uses the active membership role; Admin and Staff both retain access to shared Overview navigation.
- An unauthenticated request to a protected operation is rejected.
- A Staff user cannot assign roles, manage business settings, archive records, or access Admin-only reports.
- A user cannot read or change another business's records by changing an object ID or request data.
- A successful purchase increases stock and creates its purchase items and stock movements.
- An insufficient-stock sale is rejected, leaving the sale, line items, stock, and stock movements unchanged.
- If a purchase or sale fails partway through, none of its related database changes remain committed.
- Admin report exports contain only data for the Admin's authorized business.

### Current authorization implementation

The backend has reusable `IsBusinessMember` and `IsBusinessAdmin` DRF permission classes. They authorize from the authenticated user's `BusinessMembership` for the `business_id` URL argument; a missing business ID or membership is denied. Category and Product ViewSets use these permissions at `/api/businesses/<business_id>/categories/` and `/api/businesses/<business_id>/products/`; their querysets are scoped to that business. Admin-only `DELETE` archives the record rather than permanently deleting it. Focused API tests cover CRUD, validation, business isolation, permissions, search/filtering, archive behavior, and pagination.

Purchase and sale creation are available to Admin and Staff at `POST /api/businesses/<business_id>/purchases/` and `POST /api/businesses/<business_id>/sales/`. The server uses the URL business as trusted context, validates every referenced record, and records the header, lines, stock changes, and stock movements atomically. Product rows are locked during stock changes so concurrent sales cannot sell the same remaining units. Product quantity is returned by the product API but cannot be written directly there.

Other business-resource endpoints must apply the appropriate permission and scope their querysets to the authorized business; permission checks alone do not provide record-level data isolation.

## Notes and decisions to confirm

- Define archive behavior for records referenced by transactions; permanent deletion is not supported in the MVP.
- Define which business profile/settings fields are editable before implementing the settings screen or API.
- Define the reporting period and currency behavior before implementing financial summaries.
- Treat all client-side validation as a usability aid; the API must enforce the same business rules.
