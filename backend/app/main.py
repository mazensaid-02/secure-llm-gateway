
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.v1.router import router as v1_router
from backend.app.clients.llm_client import LLMClient
from backend.app.core.config import get_settings
from backend.app.core.exceptions import (
    http_exception_handler,
    unexpected_exception_handler,
    validation_exception_handler,
)
from backend.app.core.logging_config import configure_logging
from backend.app.services.rate_limiter import RateLimiterRegistry

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(
        base_url=settings.vllm_base_url,
        timeout=httpx.Timeout(120.0, connect=5.0),
    ) as http_client:

        app.state.llm_client = LLMClient(http_client)

        app.state.rate_limiter_registry = RateLimiterRegistry(settings)

        yield

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A secure API gateway for LLM inference.",
    debug=settings.debug,
    lifespan=lifespan,
)

app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler,
)

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)

app.add_exception_handler(
    Exception,
    unexpected_exception_handler,
)

app.include_router(health_router)

app.include_router(
    v1_router,
    prefix=settings.api_v1_prefix,
)
