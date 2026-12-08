# Wiremit Transfers Service

A REST API for creating and managing USD transfers, built with FastAPI and PostgreSQL. API docs are available at [http://localhost:8000/docs](http://localhost:8000/docs).

## Why backend

I chose backend development to focus on API design, business logic, data management, and reliability. I’m interested in how systems work behind the scenes and how their components communicate. Because this is a financial service, I wanted to prioritize accurate calculations, validation, data integrity, and a maintainable, well-tested API. I built the backend and supporting infrastructure rather than a web or mobile frontend.

## Run with Docker

Requires Docker Compose. Set `POSTGRES_PASSWORD` in `.env`, then run:

```bash
cp .env.example .env
docker compose up --build
```

The API is at `http://localhost:8000`; PostgreSQL is published on port `5433`. On first startup, `database/schema.sql` creates the tables and loads sample data.

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service and database health |
| `POST` | `/transfers` | Create a PENDING transfer |
| `GET` | `/transfers/{id}` | Get a transfer |
| `PATCH` | `/transfers/{id}/cancel` | Cancel a PENDING transfer |
| `GET` | `/customers/{id}/transfers` | List a customer's transfers; optional status filter |

Fees are 3% of the amount, rounded half-up to cents, with a USD 2.00 minimum. Amounts must be between USD 10.00 and 1,000.00. See `database/queries.sql` for reporting queries.

## Tests

Run the API tests against a PostgreSQL test database:

```bash
TEST_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/transfers_test pytest -v
```

The test database must be initialized with `database/schema.sql`. GitHub Actions also runs the tests on pushes and pull requests.

## Scope and next steps

There is no frontend or endpoint to mark transfers PAID or FAILED. Next, I’d add authentication and authorization, idempotency for transfer creation, payment-provider callbacks with status history, migrations, connection pooling, and pagination.
