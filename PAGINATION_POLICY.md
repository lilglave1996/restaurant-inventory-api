# Restaurant Inventory API — Pagination Policy

## Endpoint

GET /inventory-items

Authentication is required through the existing JWT
require_auth decorator.

## Query Parameters

| Parameter | Default | Minimum | Maximum |
| --- | --- | --- | --- |
| page | 1 | 1 | 1000000 |
| per_page | 10 | 1 | 100 |

Both parameters must be positive integers.

Non-numeric, fractional, zero, negative, empty,
duplicate, and over-limit values are rejected with
HTTP 400 using the existing JSON error convention.

Example error:

    {"error": "per_page must be between 1 and 100"}

## Database-Level Pagination

The endpoint uses Flask-SQLAlchemy db.paginate()
with an ownership-filtered SQLAlchemy SELECT statement.

The database applies LIMIT and OFFSET rather than
retrieving every inventory item into Python memory.

The offset is calculated as:

    offset = (page - 1) * per_page

The query orders results by InventoryItem.id in
ascending order for deterministic pagination.

The count query uses the same ownership filter.

## Response Contract

Successful requests return HTTP 200 with a JSON
object containing the following fields:

- items: Inventory records on the requested page.
- page: Requested page number.
- per_page: Requested page size.
- total: Total inventory records owned by the user.
- pages: Total number of available pages.

The total number of pages is calculated by rounding
total / per_page upward.

Example response for a valid page beyond the end:

    {
        "items": [],
        "page": 4,
        "per_page": 10,
        "total": 23,
        "pages": 3
    }

An empty inventory returns total=0 and pages=0.

Valid pages beyond the available results return
HTTP 200 with an empty items collection, not 404.

## Authentication and Ownership

The query filters by g.current_user_id before
pagination is applied.

Both returned items and pagination metadata are
restricted to the authenticated user's inventory.

Missing or invalid authentication returns HTTP 401.

Existing item-level ownership protections remain
unchanged. Non-owner GET, PATCH, and DELETE
requests continue returning HTTP 404.

## Compatibility

The inventory list endpoint previously returned
a bare JSON array.

It now returns a JSON object containing items
and pagination metadata.

Existing clients must read the items property
instead of treating the entire response as an array.

POST, individual GET, PATCH, and DELETE response
contracts remain unchanged.

## Verification Results

Verified on December 7, 2026.

All 81 live HTTP regression checks passed.

| Test category | Passed |
| --- | --- |
| Authentication and test user setup | 9 |
| Inventory creation | 27 |
| Default and explicit pagination | 10 |
| Ownership isolation | 7 |
| Invalid query parameters | 18 |
| Authentication regression | 2 |
| CRUD and pagination regression | 8 |
| Total | 81 |

The live HTTP tests verified:

- Default pagination.
- Explicit page numbers and page sizes.
- Partial final pages.
- Empty out-of-range pages.
- Minimum and maximum page sizes.
- Maximum valid page number.
- Stable ordering across repeated requests.
- Ownership-isolated items and totals.
- Empty inventories.
- Invalid query parameter rejection.
- Existing authentication and CRUD behavior.
- Updated pagination totals after deletion.

## SQL Verification

All nine SQL pagination verification checks passed.

Actual executed page query included:

    WHERE inventory_items.user_id = ?
    ORDER BY inventory_items.id ASC
    LIMIT ? OFFSET ?

Actual parameters:

    (26, 5, 5)

This verified page=2 and per_page=5 for
authenticated test user 26.

The second inventory query used COUNT(*) with
the same user_id ownership filter.

Exactly two inventory SQL statements were
executed during the verified request.

The SQL event listener was removed after testing.

## Test Cleanup

All 27 disposable inventory items were deleted.

Cleanup failures: 0.

Four disposable test user accounts remain in
the development database.

Test passwords and JWTs were not printed.

## Current Scope and Limitations

Pagination currently applies only to
GET /inventory-items.

Offset-based pagination can become less efficient
for very large offsets.

Ordering by ID provides deterministic results
for an unchanged dataset, but concurrent inserts
or deletions can shift page boundaries.

Cursor-based pagination is outside the scope
of this implementation.
