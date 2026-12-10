# Database Design

## Design goals

- Represent the business records needed for the MVP.
- Keep each business's data isolated.
- Preserve purchase and sales history.
- Make stock changes traceable.
- Enforce important relationships and uniqueness rules in the database where practical.

The initial Django model layer now implements the core entities described here. The ER diagram remains conceptual: it does not show every implemented field or constraint. The implementation choices and remaining limitations are recorded below.

## Initial Django model implementation

| Django app | Models |
| --- | --- |
| `accounts` | `User`, `Business`, `BusinessMembership` |
| `inventory` | `Category`, `Product`, `StockMovement` |
| `suppliers` | `Supplier` |
| `customers` | `Customer` |
| `orders` | `Purchase`, `PurchaseItem`, `Sale`, `SaleItem` |

`accounts.User` extends Django's `AbstractUser`, retaining its username, password, and standard authentication fields. `BusinessMembership` references this configured user model; Admin and Staff roles remain membership-specific rather than global user roles. The registration API creates the user, a new Business, and the user's initial Admin membership in one database transaction. Login authenticates with Django and establishes a session; logout flushes the current session. JWT is not used. The Category and Product ViewSets apply reusable DRF membership/Admin permissions for the `business_id` URL argument and scope their querysets to that business. `analytics` and `ai_assistant` currently have no persistent models.

The models include created/updated timestamps where applicable and archive flags for categories, products, suppliers, and customers. Product cost and selling prices default to 0.00 and use decimal fields with two fractional places, matching purchase and sale line-item unit costs and prices. Product quantity and reorder level use decimal fields with three fractional places. Purchase and sale line-item quantities use the same precision. A currency and unit-of-measure system have not been defined.

Database constraints enforce one membership per user/business pair, Admin/Staff membership roles, SKU uniqueness within a business, nonnegative product stock and reorder levels, positive transaction-item quantities, nonnegative line-item prices, and a stock movement's source/sign relationship. A stock movement references exactly one purchase or sale line item; purchase movements must have a positive quantity delta and sale movements a negative one. Historical transaction/product references use `PROTECT`.

Model `clean()` methods check that related products, categories, suppliers, customers, and stock-movement sources belong to the same business. Inventory serializers validate that product prices are nonnegative and that an assigned category belongs to the authorized business supplied in serializer context. Supplier and Customer serializers use that same trusted business context when creating records, reject client-supplied business IDs, and require a name. Transaction serializers validate active same-business products and contacts; transaction services recheck product ownership and active status while locking products. Django does not call `full_clean()` automatically from `save()`, and direct ORM writes can bypass serializer/service validation. Cross-table business consistency is not enforced by the current database constraints.

Category, Product, Supplier, and Customer serializers and business-scoped ViewSets are implemented. Their endpoints use the authorized business context, search, filters, and page-number pagination; Admin-only `DELETE` archives records. Product `quantity_on_hand` is read-only through the catalog API; stock changes are recorded through purchase and sale creation. Supplier and customer collections are available at `/api/businesses/<business_id>/suppliers/` and `/api/businesses/<business_id>/customers/`. Purchase and sale creation are available at `/api/businesses/<business_id>/purchases/` and `/api/businesses/<business_id>/sales/`. These endpoints validate nonempty item lists and active same-business references, then atomically create the transaction, line items, stock movements, and product stock updates. Sale stock is rechecked while affected product rows are locked in ascending ID order, including aggregate quantities for duplicate product lines. Reports are not implemented. The database does not derive or reconcile `Product.quantity_on_hand` from movements, so all stock-changing workflows must keep both representations synchronized. The models themselves do not enforce that a purchase or sale has at least one item; the creation serializers enforce it for these API routes.

## Proposed entities

| Entity | Purpose | Important relationships |
| --- | --- | --- |
| Business | A tenant boundary for a small business's data. | Has users/memberships, products, categories, suppliers, customers, and transactions. |
| User | An authenticated person. | Belongs to or is associated with one or more businesses through membership; does not hold a global business role. |
| BusinessMembership | Connects a user to a business and stores their role in that business. | References one User and one Business; supports business-scoped authorization and has an Admin or Staff role. A user-business pair should have at most one membership. |
| Category | Groups products for organization and reporting. | Belongs to a Business; may have many Products. |
| Product | A sellable or purchasable inventory item. | Belongs to a Business and optionally a Category; referenced by transaction items and stock movements. |
| Supplier | A source for purchased products. | Belongs to a Business; may be referenced by Purchases. |
| Customer | A recipient of sales. | Belongs to a Business; may be referenced by Sales. |
| Purchase | A purchase transaction header. | Belongs to a Business and may reference a Supplier; has one or more PurchaseItems. |
| PurchaseItem | A product, quantity, and price within a purchase. | References one Purchase and one Product. |
| Sale | A sales transaction header. | Belongs to a Business and may reference a Customer; has one or more SaleItems. |
| SaleItem | A product, quantity, and price within a sale. | References one Sale and one Product. |
| StockMovement | An auditable inventory change. | References a Business and Product, and identifies the related purchase or sale where applicable. |

## Relationship overview

The ER diagram is conceptual. The listed attributes show important identifiers and relationships, not the final Django model fields.

```mermaid
erDiagram
    BUSINESS {
        bigint id PK
        string name
    }
    USER {
        bigint id PK
        string email
    }
    BUSINESS_MEMBERSHIP {
        bigint id PK
        bigint business_id FK
        bigint user_id FK
        string role
    }
    CATEGORY {
        bigint id PK
        bigint business_id FK
        string name
    }
    PRODUCT {
        bigint id PK
        bigint business_id FK
        bigint category_id FK
        string sku
        decimal cost_price
        decimal selling_price
        decimal quantity
        decimal reorder_level
    }
    SUPPLIER {
        bigint id PK
        bigint business_id FK
        string name
    }
    CUSTOMER {
        bigint id PK
        bigint business_id FK
        string name
    }
    PURCHASE {
        bigint id PK
        bigint business_id FK
        bigint supplier_id FK
        datetime created_at
    }
    PURCHASE_ITEM {
        bigint id PK
        bigint purchase_id FK
        bigint product_id FK
        decimal quantity
        decimal unit_cost
    }
    SALE {
        bigint id PK
        bigint business_id FK
        bigint customer_id FK
        datetime created_at
    }
    SALE_ITEM {
        bigint id PK
        bigint sale_id FK
        bigint product_id FK
        decimal quantity
        decimal unit_price
    }
    STOCK_MOVEMENT {
        bigint id PK
        bigint business_id FK
        bigint product_id FK
        decimal quantity_delta
        bigint purchase_item_id FK
        bigint sale_item_id FK
        datetime created_at
    }

    BUSINESS ||--o{ BUSINESS_MEMBERSHIP : has
    USER ||--o{ BUSINESS_MEMBERSHIP : joins
    BUSINESS ||--o{ CATEGORY : owns
    BUSINESS ||--o{ PRODUCT : owns
    CATEGORY o|--o{ PRODUCT : classifies
    BUSINESS ||--o{ SUPPLIER : owns
    BUSINESS ||--o{ CUSTOMER : owns
    BUSINESS ||--o{ PURCHASE : records
    SUPPLIER o|--o{ PURCHASE : supplies
    PURCHASE ||--|{ PURCHASE_ITEM : contains
    PRODUCT ||--o{ PURCHASE_ITEM : purchased
    BUSINESS ||--o{ SALE : records
    CUSTOMER o|--o{ SALE : buys
    SALE ||--|{ SALE_ITEM : contains
    PRODUCT ||--o{ SALE_ITEM : sold
    BUSINESS ||--o{ STOCK_MOVEMENT : records
    PRODUCT ||--o{ STOCK_MOVEMENT : changes
```

In Mermaid ER notation, `||` means exactly one, `o|` means zero or one, and `o{` means zero or many. A business can have many memberships; a user can belong to multiple businesses, with one role per membership. The user-business pair must be unique.

A Product may have no Category or one Category. A Purchase may have no Supplier, and a Sale may have no Customer. Each transaction item belongs to exactly one transaction and one Product. A product referenced by a transaction item must belong to the same Business as that transaction.

Each StockMovement belongs to a Business and Product and references the line item that caused it. Exactly one of the purchase-item or sale-item references is set. Purchase-driven quantity deltas are positive and sale-driven deltas are negative.

## Important constraints and remaining behavior

- Product SKU is unique within a business, not necessarily across all businesses.
- Product cost and selling prices default to 0.00 and use two decimal places; no currency identifier is stored.
- Transaction-item quantities must be positive; stored product stock and reorder levels must be nonnegative.
- Unit costs and prices use decimal arithmetic, not binary floating-point values.
- Purchase/sale creation services wrap the header, items, stock movements, and product stock updates in `transaction.atomic()`. An exception rolls back all of those writes.
- Purchase and sale services lock affected products in ascending primary-key order with `select_for_update()`. Sales sum repeated product lines and check available stock while the locks are held, preventing concurrent requests from overselling.
- Historical purchase and sale records must be retained and cannot be edited, cancelled, or permanently deleted in the MVP. Protective foreign keys help preserve references, but transaction immutability and correction workflows are not implemented.
- All API lookups must enforce business ownership, even when a client supplies a valid record ID.
- Admin and Staff permissions are checked against the membership for the business being accessed, not against a role supplied by the client.

## Stock representation

The initial models store a current quantity on Product for efficient reads and include a StockMovement ledger. Purchase and sale creation update both representations in the same database transaction. A later design review can consider deriving stock entirely from movements, trading simpler audit reconstruction for more expensive aggregation.

## Open design questions

- How are returns, cancellations, damaged stock, and manual stock adjustments represented?
- Which currency and unit-of-measure rules apply, and is the selected decimal precision sufficient?
- Can Admins restore archived products or categories, and can they archive records referenced by transaction history?
