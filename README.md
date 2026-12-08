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


## Tests

Run the API tests against a PostgreSQL test database:

```bash
TEST_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/transfers_test pytest -v
```

The test database must be initialized with `database/schema.sql`. GitHub Actions also runs the tests on pushes and pull requests.

## Scope and next steps
I would include DTOs to transfer my data and use ORM instead of typing the queries myself as that would improve my productivity, and database portablility and relationship handlinding if any migrations are done. 
There is no frontend to use the APIs as i was using Swagger and wanted to avoid CORS errors as i was racing with time. Next,i would add authentication and authorization, idempotency for transfer creation, payment-provider callbacks with status history, migration and pagination.
