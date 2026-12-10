# Restaurant Inventory API

## Project Overview

The Restaurant Inventory API is a Flask-based backend
designed to help restaurants manage inventory items,
track stock levels, and support inventory management.

## Current Development Status

The initial application structure includes a Flask
application factory, environment-specific configuration,
SQLAlchemy, Flask-Migrate, and an inventory blueprint.

Application features will be implemented incrementally
on dedicated development branches to keep main stable.

## Setup and Installation

Clone the repository and enter the project directory:

```bash
git clone https://github.com/lilglave1996/restaurant-inventory-api.git
cd restaurant-inventory-api
```

Create and activate a Python virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install the project dependencies:

```bash
pip install -r requirements.txt
```

Create a local environment configuration file:

```bash
cp .env.example .env
```

Replace the placeholder values in `.env` with your
own configuration before starting the application.

## Environment Variables

The application uses python-dotenv to load environment
variables from a local `.env` file.

| Variable | Purpose |
| --- | --- |
| JWT_SECRET | Secret intended for signing and verifying JWT authentication tokens. |
| DATABASE_URL | Database connection URI used by SQLAlchemy. |

Generate a secure JWT secret using:

```bash
python -c "import secrets; print(secrets.token_hex(64))"
```

Use the generated value for JWT_SECRET in your local
.env file.

For local development, configure DATABASE_URL as:

```dotenv
DATABASE_URL=sqlite:///dev.db
```

Flask-SQLAlchemy resolves relative SQLite database paths
inside the Flask instance directory. Therefore,
sqlite:///dev.db points to instance/dev.db.

The development configuration falls back to this SQLite
database when DATABASE_URL is not provided. Testing and
production require an explicitly configured DATABASE_URL.

JWT_SECRET is currently loaded into the application
configuration in preparation for authentication.

The real .env file must never be committed to Git.
The .env.example file documents the required configuration
without exposing actual secrets.

## Database Migrations

The application uses Flask-SQLAlchemy for database access
and Flask-Migrate for database schema management.

Flask-Migrate is initialized through the application
factory in app/__init__.py.

The migration directory and database models have not
been created yet.

Once database models are implemented and registered with
SQLAlchemy, initialize the migration directory once:

```bash
flask --app app db init
```

Generate the initial migration:

```bash
flask --app app db migrate -m "Create initial inventory schema"
```

Review the generated migration before applying it:

```bash
flask --app app db upgrade
```

After the migrations directory has been created and
committed, developers cloning the repository should
apply existing migrations using:

```bash
flask --app app db upgrade
```

Migration scripts should be tracked in Git, while local
database files and the instance directory remain ignored.

## Project Structure

```text
restaurant-inventory-api/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── extensions.py
│   └── inventory.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

- app/__init__.py: Creates and configures the Flask
  application through the application factory.
- app/config.py: Defines development, testing, and
  production configuration classes.
- app/extensions.py: Defines the SQLAlchemy and
  Flask-Migrate extension instances.
- app/inventory.py: Defines the inventory blueprint
  with the /inventory-items URL prefix. Future inventory
  endpoints will be organized within this blueprint.
- .env.example: Provides a shareable environment
  configuration template.
- .gitignore: Excludes secrets, local databases, virtual
  environments, and generated files from Git.
- requirements.txt: Lists the project dependencies.
- README.md: Documents the project and its setup process.

## Running the Application

After installing dependencies and configuring the
environment variables, start the development server:

```bash
flask --app app run
```

The default local server address is:

http://127.0.0.1:5000

The application currently contains the initial Flask
structure and inventory blueprint. Inventory routes,
database models, and authentication functionality will
be implemented in later development stages.

## Docker Compose with PostgreSQL

The Restaurant Inventory API supports a containerized
environment using Docker Compose with two services:

- web: Flask API served by Gunicorn on port 8000.
- db: PostgreSQL 16 database server.

### Environment Configuration

For a fresh installation, create a local environment file:

```bash
cp -n .env.example .env
chmod 600 .env
```

Configure JWT_SECRET, POSTGRES_USER, POSTGRES_PASSWORD,
and POSTGRES_DB in the local .env file before starting
the services. Use a strong, URL-safe PostgreSQL password,
such as a randomly generated hexadecimal value.

The Compose configuration constructs DATABASE_URL using
the postgresql+psycopg driver and the db service hostname
instead of localhost.

The .env file is excluded from Git and the Docker build
context. Only .env.example, containing placeholder
credentials, is committed.

### Build and Start Services

```bash
docker compose up --build -d
docker compose ps
```

PostgreSQL uses a pg_isready healthcheck. The web service
waits until the database becomes healthy before starting.

The API is published at http://127.0.0.1:8000.
PostgreSQL is accessible through the internal Compose
network without publishing its port to the host.

### Apply Database Migrations

```bash
docker compose exec web flask \
  --app "app:create_app(config_name='production')" \
  db upgrade
```

Verify the migration revision:

```bash
docker compose exec web flask \
  --app "app:create_app(config_name='production')" \
  db current
```

### Verify API Health

```bash
curl -i http://127.0.0.1:8000/health
```

Expected response: HTTP 200 OK with {"status":"ok"}.

### Inspect Service Logs

```bash
docker compose logs db
docker compose logs web
```

### Stop and Recreate Services

```bash
docker compose down
docker compose up -d
```

PostgreSQL data is stored in the named postgres_data
volume mounted at /var/lib/postgresql/data.

Removing and recreating the containers does not remove
the named volume. Existing user accounts and inventory
records remain available after recreation.

WARNING: docker compose down -v removes the named
volume and its stored database records. Do not use
this option unless intentionally resetting the database.

### Verified Results

The following operations were successfully tested
against the containerized PostgreSQL database:

- PostgreSQL healthcheck: PASS
- Gunicorn production startup: PASS
- Database migrations: 19a41c204c76 (head)
- API health endpoint: HTTP 200
- User registration: HTTP 201
- User login: HTTP 200
- Authenticated inventory creation: HTTP 201
- Authenticated inventory retrieval: HTTP 200
- Container removal and recreation: PASS
- Existing user login after recreation: HTTP 200
- Persisted inventory retrieval: HTTP 200
- Original and persisted inventory records match: PASS

The persistence test confirmed that all returned
inventory fields, including creation and update
timestamps, remained unchanged after both containers
were removed and recreated.

JWT secrets, database passwords, and authentication
tokens were not included in the verification output.
