"""Shared fixtures for identity tests.

In-memory SQLite per-test wired into the FastAPI app via
``dependency_overrides``.
"""

from __future__ import annotations

from collections.abc import Generator, Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, StaticPool, create_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session as SqlSession
from sqlmodel import SQLModel

from identity import customer as _customer  # noqa: F401  register tables on metadata
from identity import session as _session  # noqa: F401  register tables on metadata
from identity.api import app, get_session


@pytest.fixture
def engine() -> Generator[Engine, None, None]:
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(eng)
    try:
        yield eng
    finally:
        SQLModel.metadata.drop_all(eng)
        eng.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[SqlSession]:
    return sessionmaker(bind=engine, class_=SqlSession, expire_on_commit=False)


@pytest.fixture
def session(
    session_factory: sessionmaker[SqlSession],
) -> Generator[SqlSession, None, None]:
    s = session_factory()
    try:
        yield s
    finally:
        s.close()


@pytest.fixture
def client(
    session_factory: sessionmaker[SqlSession],
) -> Generator[TestClient, None, None]:
    def _override() -> Iterator[SqlSession]:
        s = session_factory()
        try:
            yield s
        finally:
            s.close()

    api: FastAPI = app
    api.dependency_overrides[get_session] = _override
    try:
        with TestClient(api) as c:
            yield c
    finally:
        api.dependency_overrides.pop(get_session, None)
