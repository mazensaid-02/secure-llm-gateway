
from typing import Any

import httpx


class LLMClient:
    def __init__(self,http_client: httpx.AsyncClient,) -> None:
        self._http_client = http_client

    async def create_chat_completion(self,payload: dict[str, Any],) -> dict[str, Any]:
        response = await self._http_client.post(
            "/v1/chat/completions",
            json=payload,
        )

        response.raise_for_status()

        return response.json()
