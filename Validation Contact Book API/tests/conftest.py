from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.store import ContactStore

FIXED_NOW = datetime(2026, 1, 15, 9, 30, tzinfo=UTC)


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A client for a brand-new, empty app whose clock always reads ``FIXED_NOW``."""
    store = ContactStore(clock=lambda: FIXED_NOW)
    with TestClient(create_app(store=store, load_sample_contacts=False)) as test_client:
        yield test_client


@pytest.fixture
def created_at() -> str:
    """``FIXED_NOW`` as the API renders it in ``created_at``."""
    return "2026-01-15T09:30:00Z"
