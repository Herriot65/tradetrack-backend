import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def isolated_cache():
    # Rate-limit counters and cached responses must not leak between test cases.
    cache.clear()
    yield
    cache.clear()
