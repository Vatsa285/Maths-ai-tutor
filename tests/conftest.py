"""Give each test independent budgets and a clean in-memory notebook shelf."""

import pytest
from app.security import buckets
from app.config import settings
from app.session import store


@pytest.fixture(autouse=True)
def clean(request, monkeypatch):
    if not request.node.get_closest_marker("live"):
        monkeypatch.setattr(settings, "llm_mode", "replay")
    buckets.entries.clear()
    store.data.clear()
    yield
    buckets.entries.clear()
    store.data.clear()
