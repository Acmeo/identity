"""Customer model for the Identity totality.

Owns the customer entity. Construction invariants are enforced in an
explicit ``__init__`` because SQLModel ``table=True`` classes bypass
pydantic's validation chain.

Customer is one half of the attributive predicate that defines a
"valid session": a live session of a SUSPENDED customer does not
resolve. See :mod:`identity.session` for the predicate itself.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from sqlmodel import Field, SQLModel


class CustomerStatus(StrEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"


class CustomerStateError(Exception):
    """Raised when a Customer is asked to transition from an invalid state."""


class CustomerInvariantError(Exception):
    """Raised when Customer construction violates an invariant."""


class Customer(SQLModel, table=True):
    __tablename__ = "customers"

    id: str = Field(primary_key=True)
    email: str
    country_code: str
    status: CustomerStatus = Field(default=CustomerStatus.ACTIVE)

    def __init__(self, **data: Any) -> None:
        for field in ("id", "email", "country_code"):
            value = data.get(field, "")
            if not (isinstance(value, str) and value.strip()):
                raise CustomerInvariantError(f"{field} must be non-empty")
        super().__init__(**data)

    def suspend(self) -> None:
        if self.status == CustomerStatus.SUSPENDED:
            raise CustomerStateError(f"customer {self.id} is already SUSPENDED")
        self.status = CustomerStatus.SUSPENDED

    def reactivate(self) -> None:
        if self.status == CustomerStatus.ACTIVE:
            raise CustomerStateError(f"customer {self.id} is already ACTIVE")
        self.status = CustomerStatus.ACTIVE
