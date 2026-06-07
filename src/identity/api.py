"""FastAPI router for the Identity totality.

Implements the HTTP contract consumed by Sales:

  POST /v1/sessions/validate
    body: { "token": "<string>" }
    200 -> { "customer_id", "email", "country_code" }
    401 -> session invalid / expired / revoked / customer suspended
    5xx -> service unavailable

The boundary collapses every non-resolving case (unknown token, expired,
revoked, suspended customer) to a single 401. The Sales client treats
any non-200/non-401/non-5xx as a protocol error, so non-standard codes
would corrupt its state machine.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel
from sqlmodel import Session as SqlSession

from identity.config import get_settings
from identity.db import create_engine_from_settings, make_session_factory
from identity.session import (
    SessionInputError,
    load_session_with_customer,
    resolve_session,
)


def get_session() -> Iterator[SqlSession]:
    """Per-request DB session.

    Overridden by tests via ``app.dependency_overrides``.
    """
    settings = get_settings()
    engine = create_engine_from_settings(settings)
    factory = make_session_factory(engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()


SessionDep = Annotated[SqlSession, Depends(get_session)]


class ValidateRequest(BaseModel):
    token: str


class ValidateResponse(BaseModel):
    customer_id: str
    email: str
    country_code: str


app = FastAPI(title="identity", version="0.1.0")


@app.post("/v1/sessions/validate")
def validate_session(body: ValidateRequest, db: SessionDep) -> ValidateResponse:
    try:
        loaded = load_session_with_customer(db, body.token)
    except SessionInputError as exc:
        # Empty/missing token is also "session invalid" at the boundary.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="session invalid"
        ) from exc

    if loaded is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="session invalid"
        )

    session, customer = loaded
    resolved = resolve_session(session, customer, datetime.now(UTC))
    if resolved is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="session invalid"
        )
    return ValidateResponse(
        customer_id=resolved.id,
        email=resolved.email,
        country_code=resolved.country_code,
    )


@app.get("/health")
@app.get("/v1/health")
def health() -> dict[str, str]:
    """Liveness probe. Exposed under both `/health` (docker-compose
    healthcheck target in the integration stack) and `/v1/health`."""
    return {"status": "ok"}
