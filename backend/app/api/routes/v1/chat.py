import logging
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status

from backend.app.api.dependencies import get_current_client
from backend.app.clients.llm_client import LLMClient
from backend.app.core.config import get_settings
from backend.app.db.models import Client
from backend.app.schemas.chat import ChatCompletionRequest
from backend.app.schemas.chat_responses import ChatCompletionResponse
logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)

settings = get_settings()


@router.post(
    "/completions",
    response_model=ChatCompletionResponse,
)
async def create_chat_completion(
    http_request: Request,
    chat_request: ChatCompletionRequest,
    current_client: Annotated[Client, Depends(get_current_client)],
) -> ChatCompletionResponse:

    llm_client: LLMClient = http_request.app.state.llm_client

    payload = {
        "model": settings.vllm_model,
        "messages": [
            message.model_dump()
            for message in chat_request.messages
        ],
        "max_tokens": chat_request.max_tokens,
        "temperature": chat_request.temperature,
        "chat_template_kwargs": {
            "enable_thinking": False,
        },
    }

    try:
        result = await llm_client.create_chat_completion(payload)

    except httpx.TimeoutException as exc:
        logger.exception("vLLM request timed out")

        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="The inference service timed out.",
        ) from exc

    except httpx.HTTPError as exc:
        logger.exception("Communication with vLLM failed")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The inference service is unavailable.",
        ) from exc

    return ChatCompletionResponse.model_validate(result)
