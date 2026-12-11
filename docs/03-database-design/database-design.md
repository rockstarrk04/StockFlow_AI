# Database Design

## Design Goals

- Isolate every business's operational data behind a `Business` tenant boundary.
- Preserve immutable purchase and sale history with unit cost/price snapshots.
- Keep current product stock (`Product.quantity_on_hand`) synchronized with an auditable `StockMovement` ledger.
- Enforce critical integrity, uniqueness, and non-negativity rules in both Django serializers/services and PostgreSQL constraints.

## Implemented Django Models (`12` Models)

| Django app | Models | Notes |
| --- | --- | --- |
| `accounts` | `User`, `Business`, `BusinessMembership` | `User` extends `AbstractUser` (`AUTH_USER_MODEL = 'accounts.User'`). `BusinessMembership` stores `admin` or `staff` per `(business, user)`. |
| `inventory` | `Category`, `Product`, `StockMovement` | `Category` and `Product` include `is_archived` and timestamps. `Product` stores `cost_price`, `selling_price` (`12,2` decimal), `quantity_on_hand`, and `reorder_level` (`14,3` decimal). `StockMovement` links to either `purchase_item` or `sale_item`. |
| `suppliers` | `Supplier` | Business-scoped supplier contact with `name`, `is_archived`, `created_at`, `updated_at`. |
| `customers` | `Customer` | Business-scoped customer contact with `name`, `is_archived`, `created_at`, `updated_at`. |
| `orders` | `Purchase`, `PurchaseItem`, `Sale`, `SaleItem` | Headers store `business`, optional `supplier`/`customer`, and `created_at`. Items store `product`, `quantity` (`14,3`), and `unit_cost`/`unit_price` (`12,2`). |

`analytics` and `ai_assistant` do not define persistent database tables; they read authorized `inventory` and `orders` records via Django ORM queries and aggregations.

## Relationships Overview

```mermaid
erDiagram
    BUSINESS {
        bigint id PK
        string name
    }
    USER {
        bigint id PK
        string username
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
        bool is_archived
    }
    PRODUCT {
        bigint id PK
        bigint business_id FK
        bigint category_id FK
        string name
        string sku
        decimal cost_price
        decimal selling_price
        decimal quantity_on_hand
        decimal reorder_level
        bool is_archived
    }
    SUPPLIER {
        bigint id PK
        bigint business_id FK
        string name
        bool is_archived
    }
    CUSTOMER {
        bigint id PK
        bigint business_id FK
        string name
        bool is_archived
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

## Implemented Constraints & Validation

- **Database constraints:**
  - `uniq_member_business_user`: unique `(business, user)` on `BusinessMembership`.
  - `membership_role_valid`: `role in ('admin', 'staff')`.
  - `uniq_product_business_sku`: unique `(business, sku)` on `Product`.
  - `product_quantity_nonnegative` & `product_reorder_nonnegative`: `quantity_on_hand >= 0` and `reorder_level >= 0`.
  - `purchase_item_quantity_positive` (`quantity > 0`), `purchase_item_cost_nonnegative` (`unit_cost >= 0`).
  - `sale_item_quantity_positive` (`quantity > 0`), `sale_item_price_nonnegative` (`unit_price >= 0`).
  - `stock_movement_source_sign`: `StockMovement` must reference either `purchase_item` with `quantity_delta > 0` or `sale_item` with `quantity_delta < 0`.
  - Historical foreign keys (`Business`, `Category`, `Product`, `Supplier`, `Customer`, `Purchase`, `Sale`, `PurchaseItem`, `SaleItem`) use `on_delete=models.PROTECT`.
- **Serializer & service validation:**
  - `BusinessScopedModelSerializer` assigns `business` from trusted server context and rejects client-supplied `business`, read-only fields, and non-object JSON payloads.
  - `ProductSerializer` enforces `cost_price >= 0`, `selling_price >= 0`, `reorder_level >= 0`, `(business, sku)` uniqueness, same-business active category checks, and keeps `quantity_on_hand` read-only.
  - `PurchaseCreateSerializer` / `SaleCreateSerializer` require nonempty `items` with active same-business products and contacts.
  - `create_purchase` and `create_sale` run inside `transaction.atomic()`, lock affected `Product` rows in ascending ID order with `select_for_update()`, recheck ownership/active status and aggregate sale quantities under lock, and update `Product.quantity_on_hand` and `StockMovement` together.
  - `PurchaseViewSet` and `SaleViewSet` expose only `GET` and `POST` (`405 Method Not Allowed` on `PUT`/`PATCH`/`DELETE`), preserving transaction immutability at the API layer.

## Stock Representation Notes

- `Product.quantity_on_hand` stores the current stock balance for fast reads and SQL aggregations, while `StockMovement` records every purchase and sale delta.
- All prices and costs use `DecimalField(max_digits=12, decimal_places=2)` without a stored currency identifier; quantities and reorder levels use `DecimalField(max_digits=14, decimal_places=3)`.
- Model `clean()` methods validate cross-table business consistency, while Django `save()` does not invoke `full_clean()` automatically; application code must write through serializers and order services rather than raw ORM calls.
