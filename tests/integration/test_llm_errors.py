
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.api.dependencies import get_current_client
from backend.app.api.routes.v1.chat import router
from backend.app.clients.llm_client import LLMClient
from backend.app.core.config import get_settings
from backend.app.core.exceptions import http_exception_handler
from backend.app.db.models import Client
from backend.app.services.rate_limiter import RateLimiterRegistry


@asynccontextmanager
async def lifespan_for_test(app: FastAPI):

    def simulate_connection_error(request: httpx.Request):
        if request.url.path == "/tokenize":
            return httpx.Response(
                200,
                json={"count": 10},
                request=request,
            )

        raise httpx.ConnectError(
            "Connection refused",
            request=request,
        )

    transport = httpx.MockTransport(simulate_connection_error)

    async with httpx.AsyncClient(
        base_url="http://vllm-test",
        transport=transport,
    ) as http_client:

        app.state.llm_client = LLMClient(http_client)
        app.state.rate_limiter_registry = RateLimiterRegistry(get_settings())

        yield


def test_unavailable_llm_returns_502():
    test_app = FastAPI(lifespan=lifespan_for_test)

    test_app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    test_app.include_router(router, prefix="/api/v1")
    test_app.dependency_overrides[get_current_client] = (
        lambda: Client(id=1, name="llm-error-test", is_active=True)
    )

    with TestClient(test_app) as client:
        response = client.post(
            "/api/v1/chat/completions",
            json={
                "model": "Qwen3-1.7B",
                "messages": [
                    {
                        "role": "user",
                        "content": "Explain Kubernetes.",
                    }
                ],
            },
        )

    assert response.status_code == 502

    assert response.json() == {
        "error": {
            "code": "HTTP_502",
            "message": "The inference service is unavailable.",
        }
    }


@asynccontextmanager
async def lifespan_for_timeout_test(app: FastAPI):

    def simulate_timeout(request: httpx.Request):
        if request.url.path == "/tokenize":
            return httpx.Response(
                200,
                json={"count": 10},
                request=request,
            )

        raise httpx.ReadTimeout(
            "The inference service did not respond in time",
            request=request,
        )

    transport = httpx.MockTransport(simulate_timeout)

    async with httpx.AsyncClient(
        base_url="http://vllm-test",
        transport=transport,
    ) as http_client:

        app.state.llm_client = LLMClient(http_client)
        app.state.rate_limiter_registry = RateLimiterRegistry(get_settings())

        yield


def test_llm_timeout_returns_504():
    test_app = FastAPI(lifespan=lifespan_for_timeout_test)

    test_app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    test_app.include_router(router, prefix="/api/v1")
    test_app.dependency_overrides[get_current_client] = (
        lambda: Client(id=1, name="llm-error-test", is_active=True)
    )

    with TestClient(test_app) as client:
        response = client.post(
            "/api/v1/chat/completions",
            json={
                "model": "Qwen3-1.7B",
                "messages": [
                    {
                        "role": "user",
                        "content": "Explain Kubernetes.",
                    }
                ],
            },
        )

    assert response.status_code == 504

    assert response.json() == {
        "error": {
            "code": "HTTP_504",
            "message": "The inference service timed out.",
        }
    }
