"""Seed-script tests for the Identity totality."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlmodel import Session as SqlSession

from identity.customer import Customer, CustomerStatus
from identity.seed import SEED_CUSTOMER_ID, SEED_TOKEN, seed
from identity.session import Session, resolve_session


def test_seed_inserts_integration_customer_and_session(session: SqlSession) -> None:
    seed(session)
    session.commit()

    customer = session.get(Customer, SEED_CUSTOMER_ID)
    assert customer is not None
    assert customer.email == "integration@test.local"
    assert customer.country_code == "ES"
    assert customer.status == CustomerStatus.ACTIVE

    loaded = session.get(Session, SEED_TOKEN)
    assert loaded is not None
    assert loaded.customer_id == SEED_CUSTOMER_ID
    assert loaded.revoked_at is None
    assert resolve_session(loaded, customer, datetime.now(UTC)) is customer


def test_seed_is_idempotent(session: SqlSession) -> None:
    seed(session)
    session.commit()
    seed(session)
    session.commit()
    customer = session.get(Customer, SEED_CUSTOMER_ID)
    loaded = session.get(Session, SEED_TOKEN)
    assert customer is not None
    assert loaded is not None
