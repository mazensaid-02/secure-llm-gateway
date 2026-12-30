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

    registry = http_request.app.state.rate_limiter_registry

    client_limiters = registry.get_for_client(current_client.id)

    if not client_limiters.concurrency.acquire():
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many concurrent requests.",
        )

    try:
        if not client_limiters.requests.allow_request():
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Request rate limit exceeded.",
            )

        messages = [
            message.model_dump()
            for message in chat_request.messages
        ]

        try:
            prompt_tokens = await llm_client.count_chat_tokens(
                messages=messages,
                model=settings.vllm_model,
            )

        except httpx.TimeoutException as exc:
            logger.exception("vLLM tokenization timed out")

            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="The inference service timed out during tokenization.",
            ) from exc

        except httpx.HTTPError as exc:
            logger.exception("vLLM tokenization failed")

            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to tokenize the chat request.",
            ) from exc

        reserved_tokens = prompt_tokens + chat_request.max_tokens

        if not client_limiters.tokens.allow_tokens(reserved_tokens):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Token rate limit exceeded.",
            )

        payload = {
            "model": settings.vllm_model,
            "messages": messages,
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

    finally:
        client_limiters.concurrency.release()