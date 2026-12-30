from backend.app.core.config import get_settings
from backend.app.services.rate_limiter import RateLimiterRegistry


def test_registry_reuses_limiters_for_same_client():
    registry = RateLimiterRegistry(get_settings())

    first = registry.get_for_client(1)
    second = registry.get_for_client(1)

    assert first is second


def test_registry_creates_separate_limiters_for_different_clients():
    registry = RateLimiterRegistry(get_settings())

    client_a = registry.get_for_client(1)
    client_b = registry.get_for_client(2)

    assert client_a is not client_b

    assert client_a.requests is not client_b.requests
    assert client_a.tokens is not client_b.tokens
    assert client_a.concurrency is not client_b.concurrency