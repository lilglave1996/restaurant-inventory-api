# Restaurant Inventory API

## Project Overview

The Restaurant Inventory API is a Flask-based REST API
designed to help restaurants manage inventory items,
track stock quantities, and maintain user-specific
inventory records.

The application supports authentication, authorization,
inventory CRUD operations, pagination, input validation,
database migrations, and persistent PostgreSQL storage.

## Technology Stack

- Python 3.12
- Flask
- Flask-SQLAlchemy
- Flask-Migrate and Alembic
- PostgreSQL 16
- Psycopg
- PyJWT
- Werkzeug password hashing
- Gunicorn
- Docker and Docker Compose
- Render and Neon PostgreSQL

## Prerequisites

Install the following before running the project:

- Git
- Docker with Docker Compose v2
- Python 3 for generating local test credentials
- curl

Ensure Docker is running before continuing.

## Quick Start with Docker Compose

### 1. Clone the Repository

```bash
git clone --branch unit-4 https://github.com/lilglave1996/restaurant-inventory-api.git
cd restaurant-inventory-api
```

### 2. Configure Environment Variables

Create a local environment file with automatically
generated secrets:

```bash
python3 - <<'PY'
from pathlib import Path
import secrets

path = Path(".env")

if path.exists():
    raise SystemExit(
        ".env already exists. Existing configuration preserved."
    )

values = {
    "JWT_SECRET": secrets.token_hex(64),
    "DATABASE_URL": "sqlite:///dev.db",
    "POSTGRES_USER": "inventory_user",
    "POSTGRES_PASSWORD": secrets.token_hex(32),
    "POSTGRES_DB": "restaurant_inventory",
}

path.write_text(
    "".join(f"{key}={value}\n" for key, value in values.items())
)
path.chmod(0o600)

print("Local environment configuration created.")
PY
```

The .env file must never be committed to Git.
The .env.example file documents the configuration
without exposing actual credentials.

Docker Compose constructs the PostgreSQL DATABASE_URL
using the database service hostname, db. The SQLite
URL in the local environment file is intended for
development outside Docker.

### 3. Build and Start the Application

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Docker Compose starts two services:

- web: Flask API served by Gunicorn.
- db: PostgreSQL 16 database server.

The web service waits until PostgreSQL becomes healthy.
The Dockerfile automatically applies existing database
migrations before starting Gunicorn.

The API is available at:

http://127.0.0.1:8000

### 4. Verify Application Health

```bash
curl -i --max-time 15 http://127.0.0.1:8000/health
```

Expected status: HTTP 200 OK.

Expected response:

```json
{"status":"ok"}
```

If the application is still starting, inspect the logs
and retry the health request:

```bash
docker compose logs web
docker compose logs db
```

## Stranger-Runnable API Walkthrough

Run the following commands in the same terminal session
after the health check succeeds.

These examples generate a unique test account and keep
the password and JWT out of displayed output.

### 1. Generate Test Credentials

```bash
BASE_URL=http://127.0.0.1:8000

TEST_EMAIL="demo-$(python3 -c 'import secrets; print(secrets.token_hex(8))')@example.com"

TEST_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"

echo "Test account: $TEST_EMAIL"
```

Registration requires a valid email address and a
password between 15 and 128 characters.

### 2. Register a User

```bash
curl -i --max-time 15 \
  -X POST "$BASE_URL/register" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$TEST_EMAIL\",\"password\":\"$TEST_PASSWORD\"}"
```

Expected status: HTTP 201 Created.

The response contains the new user's ID, email address,
and creation timestamp. Passwords and password hashes
are not returned.

### 3. Log In and Capture the JWT

```bash
TOKEN=$(
  curl -fsS --max-time 15 \
    -X POST "$BASE_URL/login" \
    -H "Content-Type: application/json" \
    -d "{\"email\":\"$TEST_EMAIL\",\"password\":\"$TEST_PASSWORD\"}" |
  python3 -c 'import json, sys; print(json.load(sys.stdin)["token"])'
)

if [ -n "$TOKEN" ]; then
  echo "Login successful: JWT captured."
else
  echo "Login failed. Stop and inspect the application logs."
fi
```

Expected login status: HTTP 200 OK.

The login response contains a token field. The command
captures its value in the TOKEN shell variable without
printing the token.

Do not continue if the token was not captured.

JWTs expire after 60 minutes. Repeat the login step
when a new token is required.

### 4. Create an Inventory Item

```bash
curl -i --max-time 15 \
  -X POST "$BASE_URL/inventory-items" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Flour","quantity":25.50,"unit":"lb"}'
```

Expected status: HTTP 201 Created.

The response contains:

- id
- name
- quantity
- unit
- user_id
- created_at
- updated_at

Quantity is returned as a decimal string, such as
"25.50". Ownership is assigned by the server using
the authenticated user's identity.

### 5. Retrieve Inventory Items

```bash
curl -i --max-time 15 \
  "$BASE_URL/inventory-items?page=1&per_page=10" \
  -H "Authorization: Bearer $TOKEN"
```

Expected status: HTTP 200 OK.

The response contains an items array and pagination
metadata: page, per_page, total, and pages.

Only inventory items belonging to the authenticated
user are returned.

### 6. Verify the Authentication Boundary

```bash
curl -i --max-time 15 \
  "$BASE_URL/inventory-items"
```

Expected status: HTTP 401 Unauthorized.

Inventory endpoints require a valid Bearer token.

## Database Persistence Verification

After creating an inventory item, stop and recreate
the containers without deleting the database volume:

```bash
docker compose down
docker compose up -d
docker compose ps
```

Wait until the health endpoint returns HTTP 200:

```bash
curl -i --max-time 15 "$BASE_URL/health"
```

Retrieve the previously created inventory item:

```bash
curl -i --max-time 15 \
  "$BASE_URL/inventory-items?page=1&per_page=10" \
  -H "Authorization: Bearer $TOKEN"
```

The previously created Flour inventory item should
still exist with the same ID, quantity, ownership,
and timestamps.

If the token has expired, repeat the login step.

PostgreSQL stores its data in the named postgres_data
volume mounted at /var/lib/postgresql/data.

WARNING: docker compose down -v deletes the database
volume and its stored records. Do not use that option
unless intentionally resetting the database.

Clear the temporary authentication variables when
finished:

```bash
unset TOKEN TEST_PASSWORD TEST_EMAIL BASE_URL
```

## API Endpoints

| Method | Endpoint | Authentication | Purpose |
| --- | --- | --- | --- |
| GET | /health | No | Application health |
| POST | /register | No | Register a user |
| POST | /login | No | Obtain a JWT |
| GET | /profile | Yes | Retrieve current user |
| PATCH | /profile | Yes | Update current user email |
| GET | /admin/users | Admin | List users |
| GET | /inventory-items | Yes | List owned inventory |
| POST | /inventory-items | Yes | Create inventory item |
| GET | /inventory-items/{id} | Yes | Retrieve owned item |
| PATCH | /inventory-items/{id} | Yes | Update owned item |
| DELETE | /inventory-items/{id} | Yes | Delete owned item |

## Database Models

### User

Stores user identity, email address, password hash,
role, and account creation timestamp.

### InventoryItem

Stores the inventory item's name, quantity, unit,
owner ID, creation timestamp, and update timestamp.

The User and InventoryItem models have a one-to-many
relationship. Each inventory item belongs to one user,
and each user can own multiple inventory items.

## Authentication and Authorization

Passwords are hashed using Werkzeug before storage.

Successful login returns a JWT signed using HS256.
Tokens contain subject, role, and expiration claims.

Protected endpoints validate the token supplied through
the Authorization: Bearer header.

Inventory queries enforce ownership using the
authenticated user's ID. Cross-user inventory access
returns HTTP 404 rather than exposing another user's
records.

The administrator endpoint checks the current user's
database role and returns HTTP 403 for non-admin users.

## Pagination

GET /inventory-items supports:

- page: defaults to 1; maximum 1000000.
- per_page: defaults to 10; maximum 100.

Pagination parameters must be positive integers.
Results are ordered by inventory item ID.

## Environment Variables

| Variable | Purpose |
| --- | --- |
| JWT_SECRET | Signs and verifies JWTs |
| DATABASE_URL | SQLAlchemy database connection URI |
| POSTGRES_USER | Local Compose database username |
| POSTGRES_PASSWORD | Local Compose database password |
| POSTGRES_DB | Local Compose database name |
| PORT | Gunicorn listening port; defaults to 8000 |

Production credentials must be configured through the
hosting platform and must not be committed to Git.

## Database Migrations

Existing migration scripts are tracked in Git.

The Dockerfile automatically executes the migration
upgrade before starting Gunicorn.

Inspect the current migration revision:

```bash
docker compose exec web flask \
  --app "app:create_app(config_name='production')" \
  db current
```

Expected migration head: 19a41c204c76.

Apply existing migrations manually if necessary:

```bash
docker compose exec web flask \
  --app "app:create_app(config_name='production')" \
  db upgrade
```

Do not initialize a new migration directory when
cloning this repository.

## Local Development Without Docker

Python 3.12 is recommended.

After creating the local environment file using the
Quick Start instructions, run:

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
flask --app app db upgrade
flask --app app run
```

The development server is available at:

http://127.0.0.1:5000

The development configuration supports SQLite.
Relative SQLite database paths resolve inside the
Flask instance directory.

## Production Deployment

The application is deployed on Render using Docker
and a managed Neon PostgreSQL database.

Live API:

https://restaurant-inventory-api-f0qt.onrender.com

Public health endpoint:

https://restaurant-inventory-api-f0qt.onrender.com/health

Verify production health:

```bash
curl -i --max-time 90 \
  https://restaurant-inventory-api-f0qt.onrender.com/health
```

Expected status: HTTP 200 OK.

The production application uses Gunicorn, binds to
0.0.0.0, respects the hosting platform's PORT variable,
and applies database migrations before startup.

Production DATABASE_URL and JWT_SECRET values are
managed through Render environment configuration.

No production credentials are required to reproduce
the application locally.

## Project Structure

```text
restaurant-inventory-api/
├── app/
│   ├── __init__.py
│   ├── auth.py
│   ├── config.py
│   ├── extensions.py
│   ├── health.py
│   ├── inventory.py
│   ├── models.py
│   └── validation.py
├── migrations/
├── .dockerignore
├── .env.example
├── .gitignore
├── AUTH_SECURITY_AUDIT.md
├── CRUD_WALKTHROUGH.md
├── Dockerfile
├── ERROR_POLICY.md
├── PAGINATION_POLICY.md
├── PASSWORD_HASHING_AUDIT.md
├── README.md
├── docker-compose.yml
└── requirements.txt
```

Application responsibilities:

- app/__init__.py: Application factory and blueprints.
- app/auth.py: Authentication and authorization.
- app/config.py: Environment-specific configuration.
- app/extensions.py: SQLAlchemy and Flask-Migrate.
- app/health.py: Health endpoint.
- app/inventory.py: Inventory CRUD and pagination.
- app/models.py: Database models and relationships.
- app/validation.py: Inventory payload validation.
- migrations/: Version-controlled database migrations.
- Dockerfile: Container build and production startup.
- docker-compose.yml: Local web and database services.

## Supporting Documentation

- AUTH_SECURITY_AUDIT.md: Authentication security audit.
- PASSWORD_HASHING_AUDIT.md: Password storage audit.
- CRUD_WALKTHROUGH.md: CRUD and authorization evidence.
- ERROR_POLICY.md: API error-handling policy.
- PAGINATION_POLICY.md: Pagination behavior and limits.

## Previously Verified Results

The following operations have been successfully tested
against the containerized PostgreSQL database:

- PostgreSQL healthcheck.
- Gunicorn production startup.
- Database migrations.
- API health: HTTP 200.
- User registration: HTTP 201.
- User login: HTTP 200.
- Authenticated inventory creation: HTTP 201.
- Authenticated inventory retrieval: HTTP 200.
- Container removal and recreation.
- Existing user login after recreation: HTTP 200.
- Persisted inventory retrieval: HTTP 200.
- Original and persisted inventory records matched.

## Security and Secret Management

Never commit real environment files, JWT secrets,
passwords, database credentials, or authentication
tokens.

Local environment files and database files are excluded
from version control. The Docker build context also
excludes the local environment file.

Use separate secrets for local development and
production deployments.
