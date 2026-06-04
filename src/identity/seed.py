"""Idempotent seed for the Identity totality.

Seeds the fixtures the Sales integration tests rely on. Safe to run
multiple times: existing rows are left untouched.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlmodel import Session as SqlSession

from identity.config import get_settings
from identity.customer import Customer, CustomerStatus
from identity.db import create_engine_from_settings, make_session_factory, session_scope
from identity.session import Session

SEED_CUSTOMER_ID = "cust-integration-001"
SEED_TOKEN = "session-token-integration"


def seed(db: SqlSession) -> None:
    """Insert the integration-fixture customer and session if absent."""
    customer = db.get(Customer, SEED_CUSTOMER_ID)
    if customer is None:
        customer = Customer(
            id=SEED_CUSTOMER_ID,
            email="integration@test.local",
            country_code="ES",
            status=CustomerStatus.ACTIVE,
        )
        db.add(customer)

    session = db.get(Session, SEED_TOKEN)
    if session is None:
        now = datetime.now(UTC)
        # Long-lived session for the integration suite (10 years).
        session = Session(
            token=SEED_TOKEN,
            customer_id=SEED_CUSTOMER_ID,
            issued_at=now,
            expires_at=now + timedelta(days=365 * 10),
            revoked_at=None,
        )
        db.add(session)


def main() -> None:
    settings = get_settings()
    engine = create_engine_from_settings(settings)
    factory = make_session_factory(engine)
    with session_scope(factory) as db:
        seed(db)


if __name__ == "__main__":
    main()
