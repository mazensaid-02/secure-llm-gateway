
from typing import Any

import httpx


class LLMClient:
    def __init__(
        self,
        http_client: httpx.AsyncClient,
    ) -> None:
        self._http_client = http_client

    async def count_chat_tokens(
        self,
        messages: list[dict[str, str]],
        model: str,
    ) -> int:
        response = await self._http_client.post(
            "/tokenize",
            json={
                "model": model,
                "messages": messages,
                "add_generation_prompt": True,
                "add_special_tokens": False,
                "chat_template_kwargs": {
                    "enable_thinking": False,
                },
            },
        )

        response.raise_for_status()

        return response.json()["count"]

    async def create_chat_completion(
        self,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        response = await self._http_client.post(
            "/v1/chat/completions",
            json=payload,
        )

        response.raise_for_status()

        return response.json()
