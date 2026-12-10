# Database Design

## Design goals

- Represent the business records needed for the MVP.
- Keep each business's data isolated.
- Preserve purchase and sales history.
- Make stock changes traceable.
- Enforce important relationships and uniqueness rules in the database where practical.

This is a conceptual model. Exact field types, deletion behavior, and whether current stock is stored directly or derived from a ledger must be decided and tested during implementation.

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
        string source_type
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

Each StockMovement belongs to a Business and Product. It must also be attributable to the purchase or sale that caused it; the exact relational representation of that source is left open for implementation design. Purchase-driven quantity deltas are positive and sale-driven deltas are negative.

## Important constraints to decide and enforce

- Product SKU should be unique within a business, not necessarily across all businesses.
- Quantities must be valid positive values for transaction line items; product stock must never become negative.
- Prices and monetary totals should use decimal arithmetic, not binary floating-point values.
- A purchase or sale header, its items, stock updates, and stock movements must be handled atomically.
- Concurrent sales must be coordinated so that two requests cannot both sell the same remaining units.
- Historical purchase and sale records are retained and cannot be edited, cancelled, or permanently deleted in the MVP. Any future correction workflow must preserve an audit trail.
- All API lookups must enforce business ownership, even when a client supplies a valid record ID.
- Admin and Staff permissions are checked against the membership for the business being accessed, not against a role supplied by the client.

## Stock representation

The MVP may store a current quantity on Product for efficient reads and create a StockMovement for each change. If so, updates to both representations must occur in the same database transaction. A later design review can consider deriving stock entirely from movements, trading simpler audit reconstruction for more expensive aggregation.

## Open design questions

- How are returns, cancellations, damaged stock, and manual stock adjustments represented?
- Which currency and unit-of-measure rules apply?
- Can Admins restore archived products or categories, and can they archive records referenced by transaction history?
