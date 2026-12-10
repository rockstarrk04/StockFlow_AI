# Day 6 — Purchase and Sales Management

## 1. Today's Objective

Create business-scoped purchase and sale endpoints that keep transaction records, product stock, and the stock-movement ledger synchronized. A failed operation must leave no partial changes, and concurrent sales must not sell the same remaining stock twice.

## 2. API Requests

Both endpoints require an authenticated Admin or Staff member of the business in the URL:

- `POST /api/businesses/<business_id>/purchases/`
- `POST /api/businesses/<business_id>/sales/`

Example purchase:

```json
{
  "supplier": 12,
  "items": [
    {
      "product": 38,
      "quantity": "2.000",
      "unit_cost": "4.50"
    }
  ]
}
```

Example sale:

```json
{
  "customer": 9,
  "items": [
    {
      "product": 38,
      "quantity": "1.000",
      "unit_price": "7.25"
    }
  ]
}
```

Supplier and customer are optional. Items are required and cannot be empty. Quantities must be positive decimals. Products and optional suppliers/customers must belong to the business in the URL. The client cannot choose a different transaction business. Each purchase item requires `unit_cost`; each sale item requires a client-submitted `unit_price`. Those values are saved on the line as historical snapshots and do not follow later changes to the product's prices.

## 3. What Happens When a Sale Is Created

1. The request reaches the sale route. `IsBusinessMember` checks that the signed-in user is an Admin or Staff member of the business identified by the URL.
2. The input serializer checks the item list, required price, positive quantities, valid products, and same-business customer/products. It rejects unexpected fields such as a client-supplied `business`.
3. The service opens `transaction.atomic()` and locks the affected product rows with `select_for_update()`, ordered by product ID.
4. While those locks are held, the service sums quantities for repeated product lines and compares the total requested quantity to the current stock. An insufficient-stock result raises a validation error before a sale is written.
5. If stock is sufficient, the service creates the Sale and its SaleItems, records a negative StockMovement for each item, and decreases each Product's `quantity_on_hand`.
6. The API returns `201 Created` with the sale and its item details.

Purchase creation uses the same business validation, atomic transaction, and ordered product-row locks. It creates the Purchase and PurchaseItems, writes positive stock movements, and increases product stock. Purchase cost and sale price values are stored on their respective line items rather than read from the current product price later.

Product `quantity_on_hand` is read-only through the catalog API. This prevents a product create/update request from changing stock without a purchase/sale item and matching StockMovement.

## 4. Why Database Transactions Matter

One request changes several related records. For example, a sale writes a header, one or more items, one movement per item, and one or more product balances. If an error happens after some of those writes, `transaction.atomic()` rolls back the complete operation. That prevents a sale from being recorded without its stock reduction, or stock from changing without an auditable sale and movement.

Atomicity does not, by itself, prevent two requests from reading the same stock value. The row locks serialize sales that affect the same product. If one unit remains, the first request locks the product, checks and sells that unit, then commits. The second request waits for the lock; once it obtains the row, it sees the updated zero balance and is rejected. Ordering locks by product ID also gives multi-product transactions a consistent lock order.

## 5. Verification

Focused tests cover purchase increases, sale decreases, movement signs, historical cost/price snapshots, empty and nonpositive items, cross-business references, business-route permissions, client-supplied business rejection, duplicate product lines during oversell checks, and rollback after a failure partway through both purchase and sale operations.

The concurrent-sale test uses PostgreSQL `TransactionTestCase`, two worker threads, separate backend connection IDs, and simultaneous requests against the same last unit. It verifies one request succeeds and the other is rejected, with stock ending at zero and exactly one sale/item/movement recorded. SQLite or ordinary `TestCase` is not used as evidence for row-lock correctness.

Verified for this change:

- At Day 6 completion, `python manage.py test orders.tests --verbosity 2` passed 11 tests, including the PostgreSQL concurrency test.
- At Day 6 completion, `python manage.py test` passed 82 tests. A later Day 7 gap review added more order and inventory tests; the current counts are recorded in [Day 7](day-07.md).
- `python manage.py check`: no issues.
- `python manage.py makemigrations --check --dry-run`: no changes detected.

No schema migration was needed. Transaction editing/cancellation, transaction listing/detail routes, and reports remain outside this creation-workflow implementation. OpenAPI generation and Swagger UI were added on Day 7.
