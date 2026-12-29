from fastapi import FastAPI

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.v1.router import router as v1_router
from backend.app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A secure API gateway for LLM inference.",
    debug=settings.debug,
)

app.include_router(health_router)

app.include_router(
    v1_router,
    prefix=settings.api_v1_prefix,
)