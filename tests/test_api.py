"""HTTP-level tests for the Identity totality.

Verify byte-for-byte conformance with the Sales identity_client contract:
- 200 returns exactly { customer_id, email, country_code }
- Any non-resolving token (unknown, expired, revoked, suspended customer)
  -> 401, never 404 or 422
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session as SqlSession

from identity.customer import Customer, CustomerStatus
from identity.session import Session

NOW = datetime.now(UTC)


@pytest.fixture
def seeded(session: SqlSession) -> None:
    session.add(
        Customer(
            id="cust-integration-001",
            email="integration@test.local",
            country_code="ES",
            status=CustomerStatus.ACTIVE,
        )
    )
    session.add(
        Customer(
            id="cust-suspended",
            email="suspended@test.local",
            country_code="ES",
            status=CustomerStatus.SUSPENDED,
        )
    )
    session.add(
        Session(
            token="session-token-integration",
            customer_id="cust-integration-001",
            issued_at=NOW - timedelta(hours=1),
            expires_at=NOW + timedelta(days=365 * 10),
            revoked_at=None,
        )
    )
    session.add(
        Session(
            token="session-token-expired",
            customer_id="cust-integration-001",
            issued_at=NOW - timedelta(hours=2),
            expires_at=NOW - timedelta(hours=1),
            revoked_at=None,
        )
    )
    session.add(
        Session(
            token="session-token-revoked",
            customer_id="cust-integration-001",
            issued_at=NOW - timedelta(hours=2),
            expires_at=NOW + timedelta(hours=1),
            revoked_at=NOW - timedelta(minutes=10),
        )
    )
    session.add(
        Session(
            token="session-token-suspended-customer",
            customer_id="cust-suspended",
            issued_at=NOW - timedelta(hours=1),
            expires_at=NOW + timedelta(hours=1),
            revoked_at=None,
        )
    )
    session.commit()


def test_validate_happy_path(client: TestClient, seeded: None) -> None:
    response = client.post(
        "/v1/sessions/validate", json={"token": "session-token-integration"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "customer_id": "cust-integration-001",
        "email": "integration@test.local",
        "country_code": "ES",
    }
    # Exact three-field shape; no extras leaked.
    assert set(body.keys()) == {"customer_id", "email", "country_code"}


def test_validate_unknown_token_returns_401(client: TestClient, seeded: None) -> None:
    response = client.post(
        "/v1/sessions/validate", json={"token": "this-token-does-not-exist"}
    )
    assert response.status_code == 401


def test_validate_expired_token_returns_401(client: TestClient, seeded: None) -> None:
    response = client.post(
        "/v1/sessions/validate", json={"token": "session-token-expired"}
    )
    assert response.status_code == 401


def test_validate_revoked_token_returns_401(client: TestClient, seeded: None) -> None:
    response = client.post(
        "/v1/sessions/validate", json={"token": "session-token-revoked"}
    )
    assert response.status_code == 401


def test_validate_live_session_of_suspended_customer_returns_401(
    client: TestClient, seeded: None
) -> None:
    # The headline cross-entity invariant exposed at the HTTP boundary.
    response = client.post(
        "/v1/sessions/validate",
        json={"token": "session-token-suspended-customer"},
    )
    assert response.status_code == 401


def test_validate_empty_token_returns_401_not_422(
    client: TestClient, seeded: None
) -> None:
    # Empty string token is still a "session invalid" at the boundary, not a 422.
    response = client.post("/v1/sessions/validate", json={"token": ""})
    assert response.status_code == 401
