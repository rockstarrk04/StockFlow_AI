# Day 4 — Product and Category Management

## 1. Today's Objective

Add cost and selling price fields to the existing Product model, generate and verify the migration, and validate inventory data with serializers.

## 2. Concepts to Learn

- `DecimalField` stores monetary values in decimal form rather than binary floating-point.
- `max_digits=12` and `decimal_places=2` allow up to twelve total digits, with two digits after the decimal point.
- Model defaults let existing and newly created products begin with a price of `0.00`.
- A Django migration updates the database schema to match the model.
- `ModelSerializer` maps model fields to API data, while serializer validation rejects invalid prices and cross-business category assignments.

## 3. Work Completed

- Added `cost_price` and `selling_price` to Product.
- Both fields use two decimal places and default to `0.00`.
- Generated the inventory migration `0003_product_cost_price_product_selling_price`.
- Added focused tests for the default values and saving/reloading decimal prices.
- Added `CategorySerializer` and `ProductSerializer`.
- Product serializer validation rejects negative prices and categories from another business. The business is read-only and supplied through trusted serializer context.
- Added business-scoped Category and Product ViewSets and router URLs under `/api/businesses/<business_id>/`.
- Required membership for reads and writes; Admin-only `DELETE` archives records. Archived records are excluded by default and can be requested with `?is_archived=true`.
- Added search and exact filtering for category/archive status, plus page-number pagination (20 by default, maximum 100 per page).
- Updated the product requirements and database design documentation.

After transaction creation was implemented on Day 6, `quantity_on_hand` became read-only through the product API so a catalog request cannot change stock without a corresponding stock movement. Purchases and sales are the supported stock-changing workflows.

At the time of Day 4, supplier/customer APIs and transaction workflows remained future work. Contact APIs were added on Day 5; purchase/sale creation is covered in [Day 6](day-06.md).

## 4. Request Flow

For example, a signed-in Staff member can request:

`GET /api/businesses/7/products/?search=milk&category=3&page=1&page_size=20`

The request moves through the backend like this:

1. **HTTP request:** The client sends an HTTP request with its session cookie. Unsafe browser requests also need the CSRF token.
2. **URL:** Django matches `/api/businesses/7/` and includes the inventory routes. The DRF router matches `products/` to `ProductViewSet`; `categories/` maps to `CategoryViewSet`.
3. **ViewSet:** DRF authenticates the request and checks `IsBusinessMember` using the `business_id` from the URL. The ViewSet filters its queryset to that business, hides archived records by default, applies category/archive filters and search, then paginates the result. `DELETE` uses `IsBusinessAdmin` and archives instead of permanently deleting.
4. **Serializer:** For writes, `ProductSerializer` or `CategorySerializer` validates request fields. Product prices must be nonnegative, the category must belong to the authorized business, and the business comes from server-provided serializer context rather than request data. For reads, the serializer converts model fields into response data.
5. **Model:** The serializer and ViewSet operate on the `Product` or `Category` Django model. A Product can reference a Category, and both records belong to a Business.
6. **Database:** Django's ORM reads or writes the configured database. The API tests use a separate test database and exercise the migrations there.
7. **Response:** DRF returns JSON. List responses include `count`, `next`, `previous`, and `results`; create returns `201`, successful reads/updates return `200`, and archive returns `204`. Invalid input returns `400`, while unauthorized business access is denied.

## 5. Verification

- `python manage.py test inventory`: 28 tests passed, covering model fields, serializers, CRUD endpoints, validation, business isolation, permissions, search/filtering, archive behavior, and pagination. Django created and migrated a test database.
- `python manage.py makemigrations --check --dry-run`: no changes detected.
- `python manage.py check`: no issues.

The local development database was not migrated or modified.
