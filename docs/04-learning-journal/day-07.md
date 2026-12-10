# Day 7 — Backend Testing and API Documentation

## 1. Today's Objective

Review the tests that already exist, preserve their passing baseline, and add tests only for implemented behavior that lacks persistent coverage. Automated tests make it safer to change the backend because they can catch regressions before those changes reach users.

## 2. Unit Tests and Integration Tests

- A **unit test** focuses on a small piece of behavior, such as serializer validation or a permission rule. It helps pinpoint which rule failed.
- An **integration test** exercises multiple parts together. A DRF API test can send a request through a URL, view, serializer, and database, then check both the response and stored records.
- Both are useful: unit tests isolate rules, while API tests show whether those rules work together for a real request.

The existing suite uses both direct serializer/permission tests and API tests. Re-running these tests after a code change helps detect regressions: behavior that worked before but accidentally changed.

## 3. Coverage Review

The full backend suite passed **67 tests before the Day 7 coverage review**. Existing tests already covered session login/logout and CSRF, business permission rules, and business-scoped inventory, supplier, and customer APIs—including validation and role restrictions.

Owner registration was implemented, but did not have persistent registration-specific tests. A one-time smoke check is not a lasting regression check, so four focused API tests were added for that gap:

1. Successful signup creates a user with a hashed password, a business, and the initial Admin membership, and returns the expected safe response.
2. Client-supplied business and role fields are rejected without creating registration records.
3. A weak password is rejected without creating records.
4. A duplicate username is rejected without creating a business or membership.

These tests use the public registration route and check both its HTTP response and database effects. Existing login, permission, and catalog/contact tests were left intact rather than duplicated.

The Day 6 transaction workflows were added with focused tests for stock changes, movement history, validation, business isolation, rollback, oversell rejection, and concurrent sales. A later gap review started from the 82-test suite and added four focused cases:

1. Registration rejects missing required fields and malformed email without creating records.
2. An Admin is explicitly verified as allowed on a member-protected operation; Staff denial for Admin-only work remains covered.
3. Purchase/sale APIs reject negative prices and invalid product IDs; success tests also verify returned line-item snapshots and related IDs.
4. Product API create/update rejects client attempts to set `quantity_on_hand`. Product responses continue to include the balance, but it can only change through stock-changing workflows so the movement ledger stays synchronized.

The current full suite passes **88 tests**. Existing supplier/customer API coverage was already broad, so it was not duplicated. Two focused API-documentation tests were also added: one checks that the generated schema includes the purchase and sale creation routes, and one checks that the Swagger UI responds successfully.

## 4. API Documentation

Backend dependencies are declared in `backend/requirements.txt`. `drf-spectacular` is registered in Django settings and describes request/response serializers for the API views that do not use generic view classes.

- `GET /api/schema/` serves the machine-readable OpenAPI schema.
- `GET /api/docs/` serves Swagger UI, which loads that schema.
- `python manage.py spectacular --file "$env:TEMP\stockflow-openapi.yaml" --validate` generates and validates a schema file.

The generated schema was parsed successfully and contained 13 API paths. The endpoint tests verified the purchase/sale paths are present and that Swagger UI returns HTML successfully.

## 5. Sprint 1 Readiness Decision

**Go for Sprint 2 frontend work against the backend workflows that are implemented and tested.** The current suite passes 88 tests, including purchase/sale stock behavior, business isolation, rollback, oversell rejection, PostgreSQL concurrent sales, and API documentation access. The OpenAPI schema provides a reference contract for those existing routes.

This is not a claim that the backend is complete. Transaction listing/detail, editing/cancellation, reports, and OpenAPI descriptions for future routes remain out of scope. Defer frontend screens that depend on those missing capabilities until their backend contracts and tests exist.

## 6. Verification

From the repository root in PowerShell:

```powershell
Set-Location backend
..\venv\Scripts\python.exe manage.py spectacular --file "$env:TEMP\stockflow-openapi.yaml" --validate
..\venv\Scripts\python.exe manage.py test orders.test_api_docs --verbosity 2
..\venv\Scripts\python.exe manage.py test accounts.test_registration accounts.test_permissions inventory.tests orders.tests
..\venv\Scripts\python.exe manage.py test
..\venv\Scripts\python.exe manage.py check
..\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

The schema-generation command completed without warnings or errors, and its temporary output was parsed then removed. The API-documentation tests passed (2 tests), the full suite passed (88 tests), Django reported no system-check issues, and the migration check reported no changes. The PostgreSQL concurrency test ran rather than being skipped. Tests used temporary test databases; no models or migrations were changed.
