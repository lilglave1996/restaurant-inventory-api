# Restaurant Inventory API — Validation and Error Policy

## Consistent Error Response Format

The API follows the existing registration endpoint convention
of returning a JSON object containing a descriptive error message.

Example: `{"error": "Name is required"}`

HTTP status codes communicate the type of failure, while the
error message explains the reason for the failure.

## Factory-Level Error Handlers

The application factory registers JSON error handlers for
HTTP 400, 401, 403, 404, 405, and 500.

These handlers convert framework-generated HTTP exceptions
into JSON responses instead of Flask's default HTML error pages.

The handlers preserve the original HTTP status code and
exception headers, including the Allow header for HTTP 405.

Existing explicit JSON responses from application endpoints
remain unchanged.

## Centralized Request Validation

Inventory request validation is centralized in
app/validation.py through validate_inventory_payload().

POST uses full-payload validation and requires name, quantity,
and unit.

PATCH uses partial-payload validation and requires at least
one editable field. Omitted fields remain unchanged.

Both operations enforce the same field-level validation rules:

- The request body must be a valid JSON object.
- Only name, quantity, and unit are accepted.
- Name must be a nonempty string of at most 120 characters.
- Unit must be a nonempty string of at most 30 characters.
- Leading and trailing whitespace is removed.
- Quantity must be numeric, finite, and nonnegative.
- Boolean quantities are rejected.
- Quantity cannot exceed 99999999.99.
- Quantity cannot exceed two decimal places of numeric precision.
- Client-supplied ownership fields are rejected.

The validator returns normalized values or raises ValidationError.
POST and PATCH catch this exception and return HTTP 400 with
the existing JSON error response format.

Validation completes before inventory creation or mutation.

## Authentication and Authorization Policy

HTTP 401 Unauthorized indicates missing or invalid authentication.

HTTP 403 Forbidden indicates that an authenticated user lacks
the permissions required for an operation.

A regular user requesting GET /admin/users receives HTTP 403
with the response `{"error": "Forbidden"}`.

Inventory resources use an intentional anti-enumeration policy.
Item-level GET, PATCH, and DELETE queries filter by both the
requested item ID and the authenticated user's ID.

Missing inventory items and inventory items owned by another
user produce the same HTTP 404 response:

`{"error": "Inventory item not found"}`

This prevents callers from distinguishing between nonexistent
resources and resources owned by other users through these
error responses.

PATCH checks ownership before validating or modifying the
request payload.

Inventory ownership failures intentionally return HTTP 404
rather than HTTP 403. The administrative endpoint provides
the project's role-based HTTP 403 behavior.

## HTTP Status Code Reference

| Status | Meaning |
| --- | --- |
| 200 | Successful retrieval or update |
| 201 | Successful resource creation |
| 204 | Successful resource deletion |
| 400 | Invalid request or validation failure |
| 401 | Missing or invalid authentication |
| 403 | Insufficient role permissions |
| 404 | Missing or inaccessible resource |
| 405 | Unsupported HTTP method |
| 409 | Registration conflict |
| 500 | Internal server error |

## Verification Results

Verified on December 7, 2026.

- 21 independent validation tests passed.
- 53 live HTTP regression checks passed.
- Framework-generated HTTP 404 and 405 responses returned JSON.
- The HTTP 405 Allow header was preserved.
- The health endpoint continued returning HTTP 200.
- Invalid POST requests created no inventory records.
- Invalid PATCH requests did not modify inventory records.
- Minimum and maximum quantity boundaries were accepted.
- Ownership manipulation was rejected.
- Non-owner GET, PATCH, and DELETE returned HTTP 404.
- Missing and invalid authentication returned HTTP 401.
- A regular user requesting the admin endpoint received HTTP 403.
- Successful deletion returned HTTP 204.
- Subsequent retrieval of the deleted item returned HTTP 404.

All executed validation and regression tests passed.

Test passwords and JWTs were redacted from the verification
output. The disposable inventory item was deleted after testing.
The two test user accounts remain in the development database.

## HTTP 500 Error Handling

The application factory also registers an HTTP 500 handler
using the shared JSON error response implementation.

Both explicit HTTP 500 exceptions and unexpected application
exceptions return HTTP 500 with Content-Type application/json
and the following generic response:

`{"error": "Internal Server Error"}`

Unexpected exceptions are logged internally by Flask without
exposing exception messages or tracebacks in the client response.

Verification included:

- Explicit HTTP 500 exception test passed.
- Unexpected RuntimeError test passed.
- Internal exception details were not exposed to clients.
- Health endpoint regression test passed.
- All four temporary-server live HTTP checks passed.
- Temporary test server shut down after verification.
- No permanent error-triggering routes were added.

## Current Scope

Factory-level JSON error handlers cover the six registered
HTTP status codes rather than every possible HTTP exception.

Inventory authorization intentionally uses HTTP 404.
The HTTP 403 verification comes from the administrative endpoint.
