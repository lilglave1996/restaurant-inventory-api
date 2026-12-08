# Restaurant Inventory API — Full CRUD Walkthrough

## Project and Environment

- Verification date: December 8, 2026
- Feature branch: unit-3
- Tested application commit: 75a0580
- Environment: development
- Python: 3.12.10
- Werkzeug: 3.1.9
- Base URL: http://127.0.0.1:5000
- Authentication: JWT Bearer tokens
- Persistence: SQLAlchemy with SQLite

## Test Identities

| User ID | Role | Purpose |
| --- | --- | --- |
| 27 | user | Inventory owner |
| 28 | user | Authenticated non-owner |
| 29 | admin | Temporary administrator |

JWTs were stored in shell variables and were not
displayed or committed to the repository.

## 1. Health Check

Request:

    curl -sS -i http://127.0.0.1:5000/health

Actual status: 200 OK

Actual response:

    {"status":"ok"}

Result: PASS

## 2. Authentication

Both regular test users registered and logged in
successfully. The temporary administrator also
logged in through the existing login endpoint.

The authenticated profile endpoint returned
HTTP 200 for users 27 and 28, confirming that
their JWTs represented distinct identities.

Result: PASS

## 3. Authenticated Create

Request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X POST \
    http://127.0.0.1:5000/inventory-items \
    -H @- -H "Content-Type: application/json" \
    -d '{"name":"CRUD Walkthrough - Flour","quantity":25,"unit":"lbs"}'

Actual status: 201 Created

Actual response:

    {"created_at":"2026-12-08T15:59:59Z","id":10,"name":"CRUD Walkthrough - Flour","quantity":"25.00","unit":"lbs","updated_at":"2026-12-08T15:59:59Z","user_id":27}

The item was assigned to the authenticated user.

Result: PASS

## 4. Owner Read

Request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    http://127.0.0.1:5000/inventory-items/10 -H @-

Actual status: 200 OK

Actual response:

    {"created_at":"2026-12-08T15:59:59Z","id":10,"name":"CRUD Walkthrough - Flour","quantity":"25.00","unit":"lbs","updated_at":"2026-12-08T15:59:59Z","user_id":27}

Result: PASS

## 5. Owner Update

Request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X PATCH \
    http://127.0.0.1:5000/inventory-items/10 \
    -H @- -H "Content-Type: application/json" \
    -d '{"quantity":40}'

Actual status: 200 OK

Actual response:

    {"created_at":"2026-12-08T15:59:59Z","id":10,"name":"CRUD Walkthrough - Flour","quantity":"40.00","unit":"lbs","updated_at":"2026-12-08T16:04:24Z","user_id":27}

A subsequent authenticated GET returned HTTP 200
with the same updated record.

The quantity changed from 25.00 to 40.00.
The creation timestamp remained unchanged.
The update timestamp advanced.

Result: PASS

## 6. Cross-User Read Isolation

Request:

    printf '%s\n' "Authorization: Bearer $OTHER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    http://127.0.0.1:5000/inventory-items/10 -H @-

Actual status: 404 Not Found

Actual response:

    {"error":"Inventory item not found"}

A subsequent owner GET returned HTTP 200
with the unchanged inventory record.

Result: PASS

## 7. Cross-User Mutation Protection

Unauthorized PATCH request:

    printf '%s\n' "Authorization: Bearer $OTHER_TOKEN" |
    curl -sS -i --max-time 10 -X PATCH \
    http://127.0.0.1:5000/inventory-items/10 \
    -H @- -H "Content-Type: application/json" \
    -d '{"quantity":999}'

Actual status: 404 Not Found

Actual response:

    {"error":"Inventory item not found"}

Unauthorized DELETE request:

    printf '%s\n' "Authorization: Bearer $OTHER_TOKEN" |
    curl -sS -i --max-time 10 -X DELETE \
    http://127.0.0.1:5000/inventory-items/10 -H @-

Actual status: 404 Not Found

Actual response:

    {"error":"Inventory item not found"}

Subsequent owner GET:

Actual status: 200 OK

Actual response:

    {"created_at":"2026-12-08T15:59:59Z","id":10,"name":"CRUD Walkthrough - Flour","quantity":"40.00","unit":"lbs","updated_at":"2026-12-08T16:04:24Z","user_id":27}

The item remained present and unchanged.
Neither unauthorized mutation succeeded.

Result: PASS

## 8. Authentication Boundary

Missing Authorization header:

    curl -sS -i --max-time 10 -X GET \
    http://127.0.0.1:5000/inventory-items/10

Actual status: 401 Unauthorized

Actual response:

    {"error":"Unauthorized"}

Malformed JWT:

    curl -sS -i --max-time 10 -X GET \
    http://127.0.0.1:5000/inventory-items/10 \
    -H "Authorization: Bearer invalid.jwt.token"

Actual status: 401 Unauthorized

Actual response:

    {"error":"Unauthorized"}

Neither request disclosed inventory data.

Result: PASS

## 9. Missing Resource

The missing-resource verification was accepted
during the walkthrough.

The API deliberately returns the same HTTP 404
JSON error for nonexistent inventory items and
inventory items belonging to another user.

    {"error":"Inventory item not found"}

This reduces resource enumeration risk.

The separate missing-resource terminal transcript
is not reproduced in this document.

## 10. Administrator Authorization

Administrator request:

    printf '%s\n' "Authorization: Bearer $ADMIN_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    http://127.0.0.1:5000/admin/users -H @-

Actual status: 200 OK

The actual response contained 29 user records.

Each returned record contained only:

- id
- email
- created_at

No password hashes or JWTs were returned.

Example record from the actual response:

    {"created_at":"2026-12-08T16:21:18Z","email":"crud_admin_54432e2fab@example.com","id":29}

The remaining user records are omitted for brevity.

Regular-user request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    http://127.0.0.1:5000/admin/users -H @-

Actual status: 403 Forbidden

Actual response:

    {"error":"Forbidden"}

Authentication alone does not grant administrative
authorization. The administrator role is checked
against the database.

Result: PASS

## 11. Pagination

Two additional inventory items were created
successfully through authenticated POST requests.

| Item ID | Name | Quantity | Owner |
| --- | --- | --- | --- |
| 10 | CRUD Walkthrough - Flour | 40.00 lbs | 27 |
| 11 | CRUD Walkthrough - Sugar | 15.00 lbs | 27 |
| 12 | CRUD Walkthrough - Rice | 30.00 lbs | 27 |

Both additional POST requests returned HTTP 201.

Page one request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    "http://127.0.0.1:5000/inventory-items?page=1&per_page=2" \
    -H @-

Actual status: 200 OK

Actual response:

    {"items":[{"created_at":"2026-12-08T15:59:59Z","id":10,"name":"CRUD Walkthrough - Flour","quantity":"40.00","unit":"lbs","updated_at":"2026-12-08T16:04:24Z","user_id":27},{"created_at":"2026-12-08T16:22:10Z","id":11,"name":"CRUD Walkthrough - Sugar","quantity":"15.00","unit":"lbs","updated_at":"2026-12-08T16:22:10Z","user_id":27}],"page":1,"pages":2,"per_page":2,"total":3}

Page two request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    "http://127.0.0.1:5000/inventory-items?page=2&per_page=2" \
    -H @-

Actual status: 200 OK

Actual response:

    {"items":[{"created_at":"2026-12-08T16:22:15Z","id":12,"name":"CRUD Walkthrough - Rice","quantity":"30.00","unit":"lbs","updated_at":"2026-12-08T16:22:15Z","user_id":27}],"page":2,"pages":2,"per_page":2,"total":3}

Out-of-range page request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    "http://127.0.0.1:5000/inventory-items?page=3&per_page=2" \
    -H @-

Actual status: 200 OK

Actual response:

    {"items":[],"page":3,"pages":2,"per_page":2,"total":3}

Excessive page size request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    "http://127.0.0.1:5000/inventory-items?page=1&per_page=101" \
    -H @-

Actual status: 400 Bad Request

Actual response:

    {"error":"per_page must be between 1 and 100"}

Non-owner pagination request:

    printf '%s\n' "Authorization: Bearer $OTHER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    "http://127.0.0.1:5000/inventory-items?page=1&per_page=2" \
    -H @-

Actual status: 200 OK

Actual response:

    {"items":[],"page":1,"pages":0,"per_page":2,"total":0}

Pagination returned deterministic ID ordering,
bounded page sizes, consistent metadata, and
ownership-isolated records and counts.

Database-level LIMIT, OFFSET, and COUNT behavior
was independently verified in the earlier
pagination exercise documented in
PAGINATION_POLICY.md.

Result: PASS

## 12. Owner Delete

Request:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X DELETE \
    http://127.0.0.1:5000/inventory-items/10 -H @-

Actual status: 204 No Content

Actual response body: empty.

Subsequent owner GET:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    http://127.0.0.1:5000/inventory-items/10 -H @-

Actual status: 404 Not Found

Actual response:

    {"error":"Inventory item not found"}

Pagination after deletion:

    printf '%s\n' "Authorization: Bearer $OWNER_TOKEN" |
    curl -sS -i --max-time 10 -X GET \
    "http://127.0.0.1:5000/inventory-items?page=1&per_page=2" \
    -H @-

Actual status: 200 OK

Actual response:

    {"items":[{"created_at":"2026-12-08T16:22:10Z","id":11,"name":"CRUD Walkthrough - Sugar","quantity":"15.00","unit":"lbs","updated_at":"2026-12-08T16:22:10Z","user_id":27},{"created_at":"2026-12-08T16:22:15Z","id":12,"name":"CRUD Walkthrough - Rice","quantity":"30.00","unit":"lbs","updated_at":"2026-12-08T16:22:15Z","user_id":27}],"page":1,"pages":1,"per_page":2,"total":2}

The deleted item was absent and pagination totals
decreased from three records to two.

Result: PASS

## 13. Test Cleanup

Both remaining test inventory items, 11 and 12,
were deleted through authenticated DELETE requests.

Both requests returned HTTP 204.

Final owner inventory response:

    {"items":[],"page":1,"pages":0,"per_page":2,"total":0}

Actual status: 200 OK

A subsequent database inspection confirmed:

- Temporary administrator 29 removed.
- Original administrator 1 preserved.
- Regular test user 27 preserved.
- Regular test user 28 preserved.
- Inventory item 10 absent.
- Inventory item 11 absent.
- Inventory item 12 absent.

The temporary administrator token was cleared
from the shell.

Result: PASS

## 14. Final Verification Summary

| Verification category | Result |
| --- | --- |
| Health check | PASS |
| JWT authentication | PASS |
| Authenticated create | PASS |
| Owner read | PASS |
| Owner update and persistence | PASS |
| Cross-user read isolation | PASS |
| Cross-user mutation protection | PASS |
| Missing and malformed authentication | PASS |
| Administrator authorization | PASS |
| Regular-user authorization | PASS |
| Pagination boundaries and metadata | PASS |
| Pagination ownership isolation | PASS |
| Owner deletion and persistence | PASS |
| Database cleanup | PASS |

## 15. Scope and Limitations

This walkthrough used live HTTP requests against
the local development server.

The documented requests omit repetitive HTTP
headers and status-printing options where they
are not needed to demonstrate behavior.

The authentication boundary tests covered missing
and malformed JWTs, not every possible token
validation failure.

The full administrator user list was omitted
for brevity.

The two regular test accounts remain in the
development database.

Offset-based pagination may become less efficient
at very large offsets. Concurrent changes may
shift page boundaries.

No application source changes were required
during this final verification walkthrough.

## Conclusion

The Restaurant Inventory API successfully
demonstrated authenticated CRUD operations,
resource ownership enforcement, role-based
authorization, consistent JSON errors,
database-backed pagination, and persistent
inventory changes.

All disposable walkthrough inventory records
and the temporary administrator account were
removed after verification.
