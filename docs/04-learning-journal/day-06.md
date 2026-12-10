# Day 6 — Purchase and Sales Management

## 1. Today's Objective

Record multi-item purchases and sales through business-scoped API endpoints. Keep each transaction, its line items, product stock, and stock-movement history consistent, including when requests fail or arrive concurrently.

## 2. Concepts to Learn

- **Database transaction:** A group of database changes that either all commit or all roll back.
- **Atomicity:** One ACID property. A purchase or sale must not be partly recorded.
- **`transaction.atomic()`:** Django's transaction boundary used by the order services.
- **`select_for_update()`:** Locks selected product rows until the transaction ends, coordinating competing stock changes.
- **Inventory ledger:** Stock movements record why each quantity changed; product quantity remains a cached current balance for quick reads.
- **Decimal fields:** Quantities and prices use decimal arithmetic instead of binary floating-point arithmetic.

## 3. Endpoints

Both endpoints require an authenticated Admin or Staff member of the business in the URL:

- `POST /api/businesses/<business_id>/purchases/`
- `POST /api/businesses/<business_id>/sales/`

A request contains an optional supplier or customer and a nonempty `items` list. Each item identifies a product and a positive quantity. Purchase items must include `unit_cost`; sale items must include the actual `unit_price` charged. Both values are stored on the line item as historical price snapshots. A sale does not silently substitute the product's current `selling_price`, so discounts or transaction-specific prices can be recorded.

The business is assigned from the URL by the server. A client cannot choose a different business in the request body. Every referenced contact and product must be active and belong to that same business.

Example purchase item:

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

Example sale item:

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

## 4. How a Sale Works Internally

For example, a Staff member submits a sale for three units of a product:

1. Django routes the request to the sale creation view. `IsBusinessMember` checks that the signed-in user belongs to the URL's business as Admin or Staff.
2. The view places that business in serializer context. The serializer rejects client-supplied business data, requires at least one line, validates positive decimal quantities and nonnegative prices, and checks that products and an optional customer are active and belong to the business.
3. The serializer calls the sale service. The service opens `transaction.atomic()` and locks all requested products with `select_for_update()`, ordered by product ID. The service repeats the ownership/active checks against these locked database rows.
4. It adds quantities for repeated product lines together and compares each total with the locked product's current stock. If any product has too little stock, it raises a validation error before creating the sale.
5. Once stock is sufficient, it creates the Sale and SaleItems. For each line it subtracts the quantity from `Product.quantity_on_hand` and creates a StockMovement with the matching negative quantity delta.
6. If all writes succeed, Django commits the transaction and returns the sale with its line items. If any write fails, the transaction rolls back the sale, lines, product updates, and movements together.

Purchases follow the same transaction and locking pattern, but add quantities and record positive stock-movement deltas.

## 5. Why Concurrent Sales Cannot Oversell

Suppose five units remain and two requests each try to sell four. Both requests must lock the same Product row. PostgreSQL grants the row lock to one transaction first. That request sees five, sells four, and commits with one remaining. The second request waits for the lock; after it is released, the second request reads the updated quantity of one and rejects its four-unit sale. Thus only one sale is created and stock never becomes negative.

Locking product IDs in a consistent order also reduces deadlock risk when two transactions contain several products in different input orders. The database check that stock cannot be negative is an additional safeguard, not a replacement for the locked availability check.

## 6. Inventory API Boundary

The Product API still returns `quantity_on_hand`, but clients cannot write it directly. Stock changes must come through purchase/sale workflows so the current balance and the movement ledger stay synchronized. Direct ORM writes outside these services can still bypass serializer and service rules; new stock-changing features must use the same safeguards.

## 7. Verification

- Order and inventory API suites: 47 tests passed.
- Django system check: no issues.
- Migration consistency check: no changes detected.
- The focused tests cover purchase/sale stock deltas, movement history, required unit costs and prices, historical snapshots remaining unchanged after catalog price changes, insufficient stock, duplicate product lines, missing or archived products in both workflows, zero and negative quantities, cross-business product/supplier/customer rejection, empty purchase and sale requests, client-supplied business rejection, unauthenticated access, and rollback after injected purchase and sale write failures.
- A PostgreSQL concurrency test submits two overlapping sale requests against the same five units and verifies only one four-unit sale succeeds.

Transaction history list/detail endpoints, editing/cancellation, and reporting remain outside this day's creation-route implementation.
