import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from threading import Event, Lock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.dependencies import get_current_client
from backend.app.api.routes.v1.chat import router
from backend.app.core.config import get_settings
from backend.app.db.database import get_db
from backend.app.db.models import Client
from backend.app.services.rate_limiter import RateLimiterRegistry


class FakeDBSession:
    def add(self, record):
        pass

    def commit(self):
        pass


def override_get_db():
    yield FakeDBSession()


class FakeLLMClient:
    async def count_chat_tokens(
        self,
        messages: list[dict[str, str]],
        model: str,
    ) -> int:
        return 10

    async def create_chat_completion(self, payload: dict) -> dict:
        return {
            "id": "test-completion",
            "object": "chat.completion",
            "created": 1700000000,
            "model": "Qwen3-1.7B",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "Test response",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "total_tokens": 15,
            },
        }


class SlowFakeLLMClient(FakeLLMClient):
    def __init__(self):
        self.active_requests = 0
        self.lock = Lock()
        self.two_requests_started = Event()

    async def create_chat_completion(self, payload: dict) -> dict:
        with self.lock:
            self.active_requests += 1

            if self.active_requests == 2:
                self.two_requests_started.set()

        try:
            await asyncio.sleep(1.5)
            return await super().create_chat_completion(payload)

        finally:
            with self.lock:
                self.active_requests -= 1


@asynccontextmanager
async def lifespan_for_test(app: FastAPI):
    test_settings = get_settings().model_copy(
        update={
            "rate_limit_requests_per_minute": 1,
        }
    )

    app.state.llm_client = FakeLLMClient()
    app.state.rate_limiter_registry = RateLimiterRegistry(test_settings)

    yield


@asynccontextmanager
async def concurrency_lifespan(app: FastAPI):
    test_settings = get_settings().model_copy(
        update={
            "rate_limit_requests_per_minute": 60,
            "rate_limit_max_concurrent_requests": 2,
        }
    )

    app.state.llm_client = SlowFakeLLMClient()
    app.state.rate_limiter_registry = RateLimiterRegistry(test_settings)

    yield


def test_request_rate_limit_returns_429():
    test_app = FastAPI(lifespan=lifespan_for_test)

    test_app.include_router(router, prefix="/api/v1")

    test_app.dependency_overrides[get_current_client] = (
        lambda: Client(id=1, name="rate-limit-test", is_active=True)
    )
    test_app.dependency_overrides[get_db] = override_get_db

    with TestClient(test_app) as client:
        first_response = client.post(
            "/api/v1/chat/completions",
            json={
                "model": "Qwen3-1.7B",
                "messages": [
                    {
                        "role": "user",
                        "content": "Hello",
                    }
                ],
            },
        )

        second_response = client.post(
            "/api/v1/chat/completions",
            json={
                "model": "Qwen3-1.7B",
                "messages": [
                    {
                        "role": "user",
                        "content": "Hello again",
                    }
                ],
            },
        )

    assert first_response.status_code == 200
    assert second_response.status_code == 429
    assert second_response.json()["detail"] == "Request rate limit exceeded."


def test_concurrency_limit_returns_429():
    test_app = FastAPI(lifespan=concurrency_lifespan)

    test_app.include_router(router, prefix="/api/v1")

    test_app.dependency_overrides[get_current_client] = (
        lambda: Client(id=1, name="concurrency-test", is_active=True)
    )
    test_app.dependency_overrides[get_db] = override_get_db

    request_body = {
        "model": "Qwen3-1.7B",
        "messages": [
            {
                "role": "user",
                "content": "Hello",
            }
        ],
    }

    with (
        TestClient(test_app) as client,
        ThreadPoolExecutor(max_workers=2) as executor,
    ):
            first = executor.submit(
                client.post,
                "/api/v1/chat/completions",
                json=request_body,
            )

            second = executor.submit(
                client.post,
                "/api/v1/chat/completions",
                json=request_body,
            )

            fake_llm = test_app.state.llm_client

            assert fake_llm.two_requests_started.wait(timeout=5)

            third_response = client.post(
                "/api/v1/chat/completions",
                json=request_body,
            )

            first_response = first.result(timeout=5)
            second_response = second.result(timeout=5)

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert third_response.status_code == 429
    assert third_response.json()["detail"] == "Too many concurrent requests."