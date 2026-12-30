from dataclasses import dataclass
from threading import Lock

from llm_rate_limiter import (
    ConcurrencyLimiter,
    RequestLimiter,
    TokenLimiter,
)

from backend.app.core.config import Settings


@dataclass
class ClientRateLimiters:
    requests: RequestLimiter
    tokens: TokenLimiter
    concurrency: ConcurrencyLimiter


class RateLimiterRegistry:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._clients: dict[int, ClientRateLimiters] = {}
        self._lock = Lock()

    def get_for_client(self, client_id: int) -> ClientRateLimiters:
        with self._lock:
            limiters = self._clients.get(client_id)

            if limiters is None:
                limiters = ClientRateLimiters(
                    requests=RequestLimiter(
                        requests_per_minute=self._settings.rate_limit_requests_per_minute,
                    ),
                    tokens=TokenLimiter(
                        tokens_per_minute=self._settings.rate_limit_tokens_per_minute,
                    ),
                    concurrency=ConcurrencyLimiter(
                        max_concurrent_requests=self._settings.rate_limit_max_concurrent_requests,
                    ),
                )

                self._clients[client_id] = limiters

            return limiters