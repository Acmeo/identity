# identity

Identity totality. Owns customers and sessions, and answers the
question "does this token resolve to a usable customer?" for the Sales
totality.

This is a real service with its own database and dominio, not a fake.
Session validity is an attributive predicate of the coordinated whole
(`Session` + `Customer`): `resolve_session` returns a customer only if
the session is active AND the customer is `ACTIVE`. A live session of a
suspended customer does not resolve.

## HTTP contract

```
POST /v1/sessions/validate
  body: { "token": "<string>" }
  200 -> { "customer_id", "email", "country_code" }
  401 -> session invalid / expired / revoked / customer suspended
  5xx -> not reachable
```

- Tokens are opaque strings resolved via DB lookup. No JWT, no signature,
  no OAuth.
- Any token that does not resolve produces `401`, never `404` or `422`.
  The Sales client treats any non-200/non-401/non-5xx as a protocol
  error, so non-standard statuses would corrupt its state machine.
- The 200 response contains exactly three fields: `customer_id`,
  `email`, `country_code`.

## Layout

```
src/identity/
  config.py    pydantic-settings, env_prefix=IDENTITY_
  db.py        engine + sessionmaker + session_scope
  customer.py  Customer SQLModel and domain methods
  session.py   Session SQLModel and resolve_session predicate
  api.py       FastAPI router and app
  seed.py      idempotent seed for the integration fixtures
migrations/    alembic
tests/         pytest
```

## Running

```
uv sync
uv run alembic upgrade head
uv run python -m identity.seed
uv run uvicorn identity.api:app --host 0.0.0.0 --port 8002
```

## Validation

```
uv run ruff check .
uv run mypy src
uv run pytest
```
