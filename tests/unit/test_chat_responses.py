import pytest
from pydantic import ValidationError

from backend.app.schemas.chat_responses import (
    ChatCompletionResponse,
)


def test_valid_chat_completion_response():
    response = ChatCompletionResponse(
        id="chatcmpl-123",
        object="chat.completion",
        created=1735000000,
        model="Qwen3-1.7B",
        choices=[
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "Kubernetes orchestrates containers.",
                },
                "finish_reason": "stop",
            }
        ],
        usage={
            "prompt_tokens": 12,
            "completion_tokens": 10,
            "total_tokens": 22,
        },
    )

    assert response.model == "Qwen3-1.7B"
    assert response.choices[0].message.role == "assistant"
    assert response.usage.total_tokens == 22


def test_invalid_response_role():
    with pytest.raises(ValidationError):
        ChatCompletionResponse(
            id="chatcmpl-123",
            object="chat.completion",
            created=1735000000,
            model="Qwen3-1.7B",
            choices=[
                {
                    "index": 0,
                    "message": {
                        "role": "user",
                        "content": "Hello",
                    },
                    "finish_reason": "stop",
                }
            ],
            usage={
                "prompt_tokens": 12,
                "completion_tokens": 10,
                "total_tokens": 22,
            },
        )


def test_invalid_finish_reason():
    with pytest.raises(ValidationError):
        ChatCompletionResponse(
            id="chatcmpl-123",
            object="chat.completion",
            created=1735000000,
            model="Qwen3-1.7B",
            choices=[
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "Hello",
                    },
                    "finish_reason": "unknown",
                }
            ],
            usage={
                "prompt_tokens": 12,
                "completion_tokens": 10,
                "total_tokens": 22,
            },
        )


def test_empty_choices_list():
    with pytest.raises(ValidationError):
        ChatCompletionResponse(
            id="chatcmpl-123",
            object="chat.completion",
            created=1735000000,
            model="Qwen3-1.7B",
            choices=[],
            usage={
                "prompt_tokens": 12,
                "completion_tokens": 10,
                "total_tokens": 22,
            },
        )
        