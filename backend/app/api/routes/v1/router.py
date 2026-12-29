from fastapi import APIRouter

from backend.app.api.routes.v1.chat import router as chat_router

router = APIRouter()

router.include_router(chat_router)