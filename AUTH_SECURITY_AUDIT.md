# Restaurant Inventory API - Authentication Security Audit

## Challenge: Breaking Your Own Auth

### Scope

- Course: BE106, Week 8
- Feature branch: unit-2
- Environment: Local development
- Base URL: http://127.0.0.1:5000
- Framework: Flask
- Authentication: HS256-signed JWTs
- Authorization: Persisted database roles

The objective of this audit was to verify existing authentication
and authorization controls through controlled adversarial testing
against my own local development API.

## 1. Password Storage Audit

An existing regular-user record was inspected through SQLAlchemy
in the development application context.

Actual verification output:

    Database field: password_hash
    Stored value (redacted):
    scrypt:32768:8:1$[REDACTED SALT]$[REDACTED HASH]
    Hashing method: scrypt:32768:8:1
    Total stored value length: 162
    Salt length: 16
    Hash digest length: 128
    Encoded hash format: True

The stored password field contains an encoded, salted scrypt hash
rather than a plaintext password.

Result: PASS

## 2. Incorrect Password Verification

An intentionally incorrect password was submitted for an existing
regular-user test account.

Redacted curl command:

    curl -sS -i -X POST http://127.0.0.1:5000/login \
      -H "Content-Type: application/json" \
      -d '{"email":"[REDACTED]","password":"[REDACTED]"}' \
      -w '\nHTTP Status: %{http_code}\n'

Actual response:

    HTTP/1.1 401 UNAUTHORIZED
    Server: Werkzeug/3.1.9 Python/3.12.10
    Date: Mon, 07 Dec 2026 00:39:10 GMT
    Content-Type: application/json
    Content-Length: 38
    Connection: close

    {"error":"Invalid email or password"}

    HTTP Status: 401

Expected status: 401
Actual status: 401
Classification: Authentication failure

The application rejected the incorrect credentials with a generic
error message and did not issue an authentication token.

Result: PASS

## 3. Attack 1 - Tampered JWT Signature

### Objective

Determine whether modifying a JWT signature allows unauthorized
access to a protected endpoint.

### Method

A correctly signed regular-user JWT was generated using the local
development configuration. The original token returned HTTP 200
from GET /profile.

The first character of the signature was then modified while
preserving the original header and payload.

Actual verification:

    Header unchanged: True
    Payload unchanged: True
    Signature modified: True

Redacted shell equivalent of the curl invocation:

    printf '%s\n' 'Authorization: Bearer [REDACTED]' | \
      curl -sS -i --max-time 10 -X GET \
      http://127.0.0.1:5000/profile \
      -H @- \
      -w '\nHTTP Status: %{http_code}\n'

Actual response:

    HTTP/1.1 401 UNAUTHORIZED
    Server: Werkzeug/3.1.9 Python/3.12.10
    Date: Mon, 07 Dec 2026 00:48:41 GMT
    Content-Type: application/json
    Content-Length: 25
    Connection: close

    {"error":"Unauthorized"}

    HTTP Status: 401

Expected status: 401
Actual status: 401
Classification: Authentication failure

The application rejected the modified signature, demonstrating
that JWT signature verification is enforced.

Result: BLOCKED

## 4. Attack 2 - Expired JWT

### Objective

Determine whether a correctly signed but expired JWT can access
a protected endpoint.

### Method

Two correctly signed JWTs were generated for the same regular-user
account. One expired five minutes in the future and the other
expired five minutes in the past.

The valid JWT returned HTTP 200 from GET /profile.

Actual verification:

    PASS: Valid JWT verified
    PASS: Expired JWT signature verified
    Current UTC time: 2026-12-07T00:56:25.623088+00:00
    Valid expiration: 2026-12-07T01:01:25.623088+00:00
    Expired expiration: 2026-12-07T00:51:25.623088+00:00
    PASS: PyJWT detected expired token
    Signature valid: True
    Expiration in the past: True

Redacted shell equivalent of the curl invocation:

    printf '%s\n' 'Authorization: Bearer [REDACTED]' | \
      curl -sS -i --max-time 10 -X GET \
      http://127.0.0.1:5000/profile \
      -H @- \
      -w '\nHTTP Status: %{http_code}\n'

Actual response:

    HTTP/1.1 401 UNAUTHORIZED
    Server: Werkzeug/3.1.9 Python/3.12.10
    Date: Mon, 07 Dec 2026 00:56:25 GMT
    Content-Type: application/json
    Content-Length: 25
    Connection: close

    {"error":"Unauthorized"}

    HTTP Status: 401

Expected status: 401
Actual status: 401
Classification: Authentication failure

The application rejected the expired token despite its valid
cryptographic signature.

Expiration verification was disabled only during an isolated
diagnostic check to establish signature validity. The running
application's expiration enforcement was not modified.

Result: BLOCKED

## 5. Attack 3 - Privilege Escalation

### Objective

Determine whether an authenticated regular user can access the
administrator-only GET /admin/users endpoint.

### Method

Existing regular-user and administrator accounts were retrieved
from the development database. Their persisted roles were verified
before generating correctly signed, short-lived test JWTs.

Actual verification:

    Persisted regular-user role: user
    Persisted administrator role: admin
    PASS: Signed user JWT verified
    PASS: Signed admin JWT verified

Baseline and positive control:

    Regular user GET /profile: HTTP 200
    Administrator GET /admin/users: HTTP 200

Redacted shell equivalent of the curl invocation:

    printf '%s\n' 'Authorization: Bearer [REDACTED]' | \
      curl -sS -i --max-time 10 -X GET \
      http://127.0.0.1:5000/admin/users \
      -H @- \
      -w '\nHTTP Status: %{http_code}\n'

Actual response:

    HTTP/1.1 403 FORBIDDEN
    Server: Werkzeug/3.1.9 Python/3.12.10
    Date: Mon, 07 Dec 2026 01:08:24 GMT
    Content-Type: application/json
    Content-Length: 22
    Connection: close

    {"error":"Forbidden"}

    HTTP Status: 403

Expected status: 403
Actual status: 403
Classification: Authorization failure

Relevant implementation in app/auth.py:

    current_user = db.session.get(
        User, g.current_user_id
    )

    if current_user.role != "admin":
        return jsonify({
            "error": "Forbidden"
        }), 403

The authentication decorator establishes the caller's verified
identity. The administrator endpoint retrieves the corresponding
database record and checks its persisted role.

The runtime results establish that the tested regular user was
denied access while the administrator was permitted access.
Source inspection establishes that authorization is based on
the persisted database role rather than a client-supplied role.

Result: BLOCKED

## 6. Final Results

| Security test | Expected | Actual | Result |
| --- | --- | --- | --- |
| Password storage | Encoded hash | Encoded scrypt hash | PASS |
| Incorrect password | 401 | 401 | PASS |
| Tampered JWT | 401 | 401 | BLOCKED |
| Expired JWT | 401 | 401 | BLOCKED |
| Regular user accessing admin route | 403 | 403 | BLOCKED |

All three adversarial attempts were successfully blocked.

## 7. Authentication Versus Authorization

HTTP 401 indicates that the request failed authentication because
its credentials or token were invalid.

HTTP 403 indicates that authentication succeeded, but the caller
did not have sufficient permissions to access the resource.

The tested endpoints returned the appropriate status codes and
structured JSON error responses.

## 8. Security and Testing Limitations

- All adversarial requests targeted the local development API.
- No raw JWTs, passwords, signing secrets, or environment file
  contents are included in this document.
- Password salts and hash digests have been redacted.
- Test account identifiers are omitted where unnecessary.
- Test JWTs were generated locally for controlled verification.
- No application source code or database records were modified
  during the three adversarial tests.
- No vulnerabilities were identified within the tested scenarios.
- These results do not establish resistance to every possible
  authentication or authorization attack.

## 9. Conclusion

The tested authentication and authorization controls behaved as
expected. Passwords are stored using salted scrypt hashing,
incorrect credentials are rejected, JWT signatures and expiration
claims are enforced, and administrator access is restricted
through persisted database roles.

No corrective application changes were necessary within the
scope of this challenge. The audit evidence is recorded as
documentation for review and version control.
