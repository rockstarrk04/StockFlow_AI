# Day 5 — Supplier and Customer Management

## 1. Today's Objective

Add business-scoped CRUD APIs for suppliers and customers using the existing inventory API conventions.

## 2. Concepts to Learn

- A Django `ForeignKey` represents a many-to-one relationship: many records can point to one related record.
- A Product can have zero or one Category, while a Category can have many Products.
- A Purchase can optionally reference a Supplier; a Sale can optionally reference a Customer.
- A serializer validates incoming data and uses trusted server context for values the client must not choose.
- A business-scoped queryset and permission check help ensure users can only access records belonging to a business where they are members.

## 3. Work Completed

- Added `SupplierViewSet` and `CustomerViewSet` by reusing the inventory `BusinessScopedModelViewSet`.
- Added router URLs:
  - `/api/businesses/<business_id>/suppliers/`
  - `/api/businesses/<business_id>/customers/`
- Admin and Staff members can list, create, retrieve, and update records within their business.
- Only Admin members can send `DELETE`; it archives the record rather than deleting it permanently.
- Lists exclude archived records by default. `?is_archived=true` includes archived records, `?is_archived=false` selects active records, and other values return `400 Bad Request`.
- `?search=<text>` searches supplier or customer names.
- Serializers assign the business from trusted server-side context, reject client-supplied business IDs, and require the record name.
- Added API tests for CRUD, search, archive filtering, permissions, and business isolation.
- No model or migration changes were needed.

## 4. Relationship Overview

`Product.category` is an optional foreign key. A product belongs to at most one category, and a category can be referenced by many products. The product and category must belong to the same Business.

Transactions use separate relationships: a Purchase may reference one Supplier, and a Sale may reference one Customer. Either reference can be empty, and a Supplier or Customer may be referenced by multiple transactions. The Day 5 APIs manage supplier/customer records; at that point, purchase and sale APIs were still future work. Their creation routes and stock updates are covered in [Day 6](day-06.md).

## 5. Request Flow

For example, a signed-in Staff member can request:

`GET /api/businesses/7/suppliers/?search=Northside&is_archived=false`

The request is authenticated, checked for membership in business 7, and its queryset is restricted to that business. The ViewSet applies archive filtering, name search, and pagination. On writes, the serializer validates the name and takes the business from server-provided context. `DELETE` requires an Admin and sets the archive flag.

## 6. Verification

- `python manage.py test suppliers customers`: 26 tests passed.
- `python manage.py check`: no issues.
- `python manage.py makemigrations --check --dry-run`: no changes detected.
- The focused tests used and removed a test database. No local development database was migrated or modified.
