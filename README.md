# identity

Identity totality. Owns customers and sessions, and answers the
question "does this token resolve to a usable customer?" for the Sales
totality.

This is a real service with its own database and dominio, not a fake.
Session validity is an attributive predicate of the coordinated whole
(`Session` + `Customer`): `resolve_session` returns a customer only if
the session is active AND the customer is `ACTIVE`. A live session of a
suspended customer does not resolve.

## About this reference

This repository is part of a reference implementation accompanying a
six-article series on distributed systems architecture by Alberto Casado
Martin. The series argues that most distributed systems are *attributive
totalities* — their parts only acquire meaning in relation to the whole — and
that the canonical microservices reparto routinely confuses them with
*distributive totalities* (sets of independent peers). The full list of
articles is at the bottom of this README; read at least the first and the
fourth before modifying the architecture of any repository in the reference.

### Where this repo sits in that frame

`identity` is its **own attributive totality** when analyzed on its own terms:
customers, sessions, the cross-entity invariant that defines a "valid
session". In a real organization it often serves more applications than this
one e-commerce, with its own life cycle and its own consumers. From the cut
of the e-commerce as a whole, it is a **formal part** of the e-commerce —
constitutive of identity, not a third-party component we determine from
outside.

That dual reading is why identity lives in **its own repository, with its own
database, with a real domain model and real tests** — and not as a module
inside Sales. Sales validates session tokens against identity over HTTP;
identity has no business knowing what an order is. The contract between them
is a real boundary, and the discipline that lives at real boundaries —
versioned schemas, additive evolution — applies here.

The asymmetry between identity (real, own totality) and the two fakes in this
reference (`fake-payment-gateway`, `fake-shipping-carrier`, modelled as
deliberate stubs because they are *material* parts — third parties — from our
cut) is itself part of the argument the series makes.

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

## Article series

1. [The Illusion of Microservices Independence](https://www.linkedin.com/pulse/illusion-microservices-independence-alberto-casado-martin-9kwue/)
2. [Is Going Back to Monoliths Really the Solution?](https://www.linkedin.com/pulse/going-back-monoliths-really-solution-alberto-casado-martin-qlqxe/)
3. [The Forgotten Transition: From Analysis to Design, in a Field That Stopped Asking](https://www.linkedin.com/pulse/forgotten-transition-from-analysis-design-field-alberto-casado-martin-fiwle/)
4. [The Illusion of Method: How Domain-Driven Design Hides the Question It Claims to Answer](https://www.linkedin.com/pulse/illusion-method-how-domain-driven-design-hides-claims-casado-martin-sk5ee/)
5. [Place Order: Anatomy of a Bad Cut](https://www.linkedin.com/pulse/place-order-anatomy-bad-cut-alberto-casado-martin-9wz8e/)
6. [Place Order: A Cut That Holds](https://www.linkedin.com/pulse/place-order-cut-holds-alberto-casado-martin-escve/)
