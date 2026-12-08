# Wiremit Transfers Service

A REST API for creating and managing USD transfers, built with FastAPI and PostgreSQL. API docs are available at [http://localhost:8000/docs](http://localhost:8000/docs).

## Why backend

I chose backend development to focus on API design, business logic, data management, and reliability. I’m interested in how systems work behind the scenes and how their components communicate. Because this is a financial service, I wanted to prioritize accurate calculations, validation, data integrity, and a maintainable, well-tested API. I built the backend and supporting infrastructure rather than a web or mobile frontend.

## Run with Docker
Requires Docker Compose. Set `POSTGRES_PASSWORD` in `.env`, then run:

```bash
cp .env.example .env
#Start the API and database:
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

With the containers running, create the test database once:

```bash
docker compose exec db sh -c 'createdb -U "$POSTGRES_USER" transfers_test'
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d transfers_test' < database/schema.sql
```
Then run the tests, replacing `USER` and `PASSWORD` with the values in `.env`:
```bash
pip install -r requirements.txt
TEST_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5433/transfers_test pytest -v
```

## Stop the service

Press **Ctrl+C** in the terminal running it, then remove the containers:
```bash
docker compose down
```
Your data is kept. To also delete the database and reload the schema and sample data on the next start:
```bash
docker compose down -v
```

## Scope and next steps

I did not build a frontend. I used Swagger UI to try the API, which kept me focused on the backend within the time available and avoided CORS setup.

Next, I would add:

- authentication and authorization
- idempotency for transfer creation
- payment-provider callbacks with status history
- database migrations and pagination
- an ORM, to reduce hand-written SQL and simplify relationship handling