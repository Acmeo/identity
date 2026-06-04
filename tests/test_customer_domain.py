"""Domain-level tests for the Customer entity."""

from __future__ import annotations

import pytest

from identity.customer import (
    Customer,
    CustomerInvariantError,
    CustomerStateError,
    CustomerStatus,
)


def _make(**overrides: object) -> Customer:
    defaults: dict[str, object] = {
        "id": "cust-1",
        "email": "user@example.com",
        "country_code": "ES",
        "status": CustomerStatus.ACTIVE,
    }
    defaults.update(overrides)
    return Customer(**defaults)


def test_construction_rejects_empty_email() -> None:
    with pytest.raises(CustomerInvariantError):
        _make(email="")


def test_construction_rejects_empty_country_code() -> None:
    with pytest.raises(CustomerInvariantError):
        _make(country_code="")


def test_construction_rejects_empty_id() -> None:
    with pytest.raises(CustomerInvariantError):
        _make(id="")


def test_suspend_happy_path() -> None:
    c = _make()
    c.suspend()
    assert c.status == CustomerStatus.SUSPENDED


def test_double_suspend_rejected() -> None:
    c = _make(status=CustomerStatus.SUSPENDED)
    with pytest.raises(CustomerStateError):
        c.suspend()


def test_reactivate_happy_path() -> None:
    c = _make(status=CustomerStatus.SUSPENDED)
    c.reactivate()
    assert c.status == CustomerStatus.ACTIVE


def test_double_reactivate_rejected() -> None:
    c = _make(status=CustomerStatus.ACTIVE)
    with pytest.raises(CustomerStateError):
        c.reactivate()
