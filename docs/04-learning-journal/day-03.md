# Day 3 — Authentication and Authorization

## 1. Today's Objective

Prepare the account foundation for StockFlow authentication by defining a project-owned Django User model before the account app's initial migration creates user-related tables.

## 2. Concepts to Learn

- Django's configured user model and why it should be selected before applying initial migrations.
- `AbstractUser` as a starting point for a custom user while retaining Django's standard username and password behavior.
- Password hashing through Django's user manager and password-checking methods.
- How a user account differs from a business membership and its Admin or Staff role.

JWT is not used; the selected strategy is Django session authentication. DRF permission checks remain a separate step.

## 3. Work Completed

- Added `accounts.User`, based on Django's `AbstractUser`.
- Set `AUTH_USER_MODEL` to `accounts.User`.
- Updated the initial accounts migration to create the custom User before `BusinessMembership`.
- Registered the custom User in Django admin using Django's `UserAdmin`.
- Added focused tests for the configured user model and password hashing/checking.
- Implemented `POST /api/accounts/register/` for owner signup. It creates a password-hashed user, a new business, and an initial Admin membership atomically.
- Kept role and business ID server-controlled; the endpoint rejects those fields if supplied by a client.
- The endpoint returns safe user/business/role details and does not issue a token; login is a separate step.
- Implemented `GET` and `POST /api/accounts/login/` using Django session authentication. `GET` returns the CSRF token; a valid `POST` sets the session cookie and returns safe user and membership details.
- Added CSRF protection to the login flow and configured DRF to use session authentication.
- Implemented authenticated, CSRF-protected `POST /api/accounts/logout/`; it invalidates the current session and returns `204 No Content`.
- Added focused tests for successful sessions, generic invalid-credential responses, inactive accounts, and missing CSRF tokens.
- Added tests confirming logout clears the current session and rejects unauthenticated or CSRF-invalid requests.

The existing Admin and Staff choices on `BusinessMembership` remain business-specific. Reusable DRF permission classes now check those memberships for requests that include a business ID in the URL, but no business-resource endpoint uses them yet.

## 4. Database Compatibility

The configured local PostgreSQL database had already applied the earlier accounts migrations before this custom User was introduced. The model was added to the initial accounts migration to support a fresh database, so the existing database's recorded migration history does not create the new user table.

The existing database was not reset or modified. To use the custom user model locally, configure `DB_NAME` to point to a new, empty PostgreSQL database and run `python manage.py migrate` from `backend`. Do not assume running `migrate` against the earlier database will upgrade or convert its user records.

## 5. Verification

- **Django system check:** Passed with no issues.
- **Migration consistency:** `python manage.py makemigrations --check --dry-run` reported no changes.
- **Current full test suite:** Thirteen tests passed: six business-permission tests and seven session login/logout tests.
- **Registration smoke test:** One temporary test on an isolated test database verified `201 Created`, the new user/business/Admin membership, and that the response omits the password. The current accounts test files do not contain a persistent registration test.
- **Fresh migration application:** The test runner successfully applied the initial accounts migration and the other project migrations to its temporary database.
- **Existing development database:** Left untouched; it still has the earlier migration history.

The permission tests use test-only protected views because the project has no business-resource API endpoints yet. They verify the reusable policy, not endpoint integration or queryset-level data isolation.

## 6. What I Can Explain Independently

Explain why Django needs `AUTH_USER_MODEL` before creating user-related tables, what `AbstractUser` provides, and why password verification must use Django's password-checking method rather than comparing plaintext values.

## 7. Remaining Day 3 Work

- Apply the reusable permission classes to business-resource endpoints as those APIs are implemented, and scope each endpoint's queries to the authorized business.
- Explain the frontend-to-API session and CSRF flow in the frontend integration.

## 8. Deliverable Check

| Deliverable | Status | Evidence and remaining work |
| --- | --- | --- |
| Registration works | Success path verified | An isolated smoke test confirmed `201 Created` and creation of the user, business, and initial Admin membership. Add persistent registration tests for invalid input and rejected client-supplied role/business fields. |
| Login returns valid tokens | Not implemented | Login establishes a Django session and returns a CSRF token. The CSRF token protects browser requests; it is not an authentication/access token. JWT or other bearer-token login is not part of the current session-auth design. |
| Protected APIs reject unauthenticated users | Partially implemented | Logout requires authentication and its unauthorized request test returns `403`. No business-resource APIs exist yet. |
| Admin and Staff permissions work | Partially implemented | Reusable permission classes pass tests using test-only views. Real business-resource endpoints must apply them and filter data by authorized business before this is complete. |
