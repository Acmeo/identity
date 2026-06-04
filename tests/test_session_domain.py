"""Domain-level tests for Session and the resolve_session predicate.

Exercises the cross-entity invariant of the Session+Customer totality:
a live session of a SUSPENDED customer does not resolve, and an expired
or revoked session does not resolve regardless of customer status.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from identity.customer import Customer, CustomerStatus
from identity.session import (
    Session,
    SessionInvariantError,
    SessionStateError,
    resolve_session,
)

NOW = datetime(2026, 6, 4, 12, 0, 0, tzinfo=UTC)


def _make_session(**overrides: object) -> Session:
    defaults: dict[str, object] = {
        "token": "tok-1",
        "customer_id": "cust-1",
        "issued_at": NOW - timedelta(hours=1),
        "expires_at": NOW + timedelta(hours=1),
        "revoked_at": None,
    }
    defaults.update(overrides)
    return Session(**defaults)


def _make_customer(**overrides: object) -> Customer:
    defaults: dict[str, object] = {
        "id": "cust-1",
        "email": "user@example.com",
        "country_code": "ES",
        "status": CustomerStatus.ACTIVE,
    }
    defaults.update(overrides)
    return Customer(**defaults)


def test_construction_rejects_expires_before_issued() -> None:
    with pytest.raises(SessionInvariantError):
        Session(
            token="tok-x",
            customer_id="cust-1",
            issued_at=NOW,
            expires_at=NOW - timedelta(seconds=1),
        )


def test_construction_rejects_empty_token() -> None:
    with pytest.raises(SessionInvariantError):
        Session(
            token="",
            customer_id="cust-1",
            issued_at=NOW,
            expires_at=NOW + timedelta(hours=1),
        )


def test_is_active_when_alive() -> None:
    s = _make_session()
    assert s.is_active(NOW) is True


def test_is_active_when_expired() -> None:
    s = _make_session(expires_at=NOW - timedelta(minutes=1))
    assert s.is_active(NOW) is False


def test_is_active_when_revoked() -> None:
    s = _make_session(revoked_at=NOW - timedelta(minutes=1))
    assert s.is_active(NOW) is False


def test_revoke_happy_path() -> None:
    s = _make_session()
    s.revoke(NOW)
    assert s.revoked_at == NOW
    assert s.is_active(NOW) is False


def test_double_revoke_rejected() -> None:
    s = _make_session(revoked_at=NOW - timedelta(minutes=5))
    with pytest.raises(SessionStateError):
        s.revoke(NOW)


# resolve_session predicate matrix: session(alive/expired/revoked) x customer(ACTIVE/SUSPENDED)


def test_resolve_alive_session_active_customer_returns_customer() -> None:
    s = _make_session()
    c = _make_customer(status=CustomerStatus.ACTIVE)
    assert resolve_session(s, c, NOW) is c


def test_resolve_alive_session_suspended_customer_returns_none() -> None:
    # The headline cross-entity invariant: live token alone is not enough.
    s = _make_session()
    c = _make_customer(status=CustomerStatus.SUSPENDED)
    assert resolve_session(s, c, NOW) is None


def test_resolve_expired_session_active_customer_returns_none() -> None:
    s = _make_session(expires_at=NOW - timedelta(minutes=1))
    c = _make_customer(status=CustomerStatus.ACTIVE)
    assert resolve_session(s, c, NOW) is None


def test_resolve_expired_session_suspended_customer_returns_none() -> None:
    s = _make_session(expires_at=NOW - timedelta(minutes=1))
    c = _make_customer(status=CustomerStatus.SUSPENDED)
    assert resolve_session(s, c, NOW) is None


def test_resolve_revoked_session_active_customer_returns_none() -> None:
    s = _make_session(revoked_at=NOW - timedelta(minutes=5))
    c = _make_customer(status=CustomerStatus.ACTIVE)
    assert resolve_session(s, c, NOW) is None


def test_resolve_revoked_session_suspended_customer_returns_none() -> None:
    s = _make_session(revoked_at=NOW - timedelta(minutes=5))
    c = _make_customer(status=CustomerStatus.SUSPENDED)
    assert resolve_session(s, c, NOW) is None
