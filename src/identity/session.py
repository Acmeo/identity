"""Session model and the resolve_session predicate.

Session owns an opaque token (NO JWT, no signature). Validity at the
session level is a property of the Session alone: not revoked and not
expired. But the predicate consumed by the HTTP boundary is the
*attributive* predicate of the coordinated whole (Session + Customer):
``resolve_session`` returns a Customer only if the session is active
AND the customer is ACTIVE. A live session of a suspended customer
does not resolve.

This cross-entity coupling is intentional — it is the property of the
totality, not of either part. Putting it on either model alone would
misplace the invariant.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlmodel import Field, SQLModel, select
from sqlmodel import Session as SqlSession

from identity.customer import Customer, CustomerStatus


def _to_utc_naive(dt: datetime) -> datetime:
    """Normalize datetimes to naive UTC for comparison.

    SQLite drops tzinfo on read, so even with ``DateTime(timezone=True)``
    values come back naive. Rather than depend on storage tz semantics,
    compare both sides in naive UTC.
    """
    if dt.tzinfo is not None:
        return dt.astimezone(UTC).replace(tzinfo=None)
    return dt


class SessionStateError(Exception):
    """Raised when a Session is asked to transition from an invalid state."""


class SessionInvariantError(Exception):
    """Raised when Session construction violates an invariant."""


class SessionInputError(Exception):
    """Raised for malformed inputs at the session boundary (e.g. empty token)."""


class Session(SQLModel, table=True):
    __tablename__ = "sessions"

    token: str = Field(primary_key=True)
    customer_id: str = Field(index=True, foreign_key="customers.id")
    issued_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None

    def __init__(self, **data: Any) -> None:
        for field in ("token", "customer_id"):
            value = data.get(field, "")
            if not (isinstance(value, str) and value.strip()):
                raise SessionInvariantError(f"{field} must be non-empty")
        issued_at = data.get("issued_at")
        expires_at = data.get("expires_at")
        if not isinstance(issued_at, datetime) or not isinstance(expires_at, datetime):
            raise SessionInvariantError("issued_at and expires_at must be datetimes")
        if expires_at <= issued_at:
            raise SessionInvariantError("expires_at must be strictly after issued_at")
        super().__init__(**data)

    def revoke(self, now: datetime) -> None:
        if self.revoked_at is not None:
            raise SessionStateError(f"session {self.token} is already revoked")
        self.revoked_at = now

    def is_active(self, now: datetime) -> bool:
        return self.revoked_at is None and _to_utc_naive(now) < _to_utc_naive(self.expires_at)


def load_session_with_customer(
    db: SqlSession, token: str
) -> tuple[Session, Customer] | None:
    """Look up a session by opaque token together with its customer.

    Returns ``None`` if either is missing. The boundary turns ``None`` into
    a 401; producing a 4xx other than 401 (e.g. 404) would be a contract
    violation against Sales.
    """
    if not token:
        raise SessionInputError("token must be non-empty")
    stmt = select(Session, Customer).where(
        Session.token == token,
        Session.customer_id == Customer.id,
    )
    row = db.exec(stmt).one_or_none()
    if row is None:
        return None
    return row


def resolve_session(
    session: Session, customer: Customer, now: datetime
) -> Customer | None:
    """Attributive predicate of the Session+Customer whole.

    Returns the customer iff the session is active AND the customer is
    ACTIVE. A live session of a SUSPENDED customer does not resolve;
    that is the cross-entity invariant the totality enforces.
    """
    if not session.is_active(now):
        return None
    if customer.status != CustomerStatus.ACTIVE:
        return None
    return customer
