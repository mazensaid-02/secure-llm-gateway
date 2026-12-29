from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)

class ChatCompletionRequest(BaseModel):
    model: str = Field(min_length=1)

    messages: list[ChatMessage] = Field(
        min_length=1,
        max_length=100,
    )

    max_tokens: int = Field(
        default=512,
        ge=1,
        le=2048,
    )

    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
    )