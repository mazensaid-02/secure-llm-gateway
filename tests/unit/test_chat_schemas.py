import pytest
from pydantic import ValidationError

from backend.app.schemas.chat import (
    ChatCompletionRequest,
    ChatMessage,
)


def test_valid_chat_message():
    message = ChatMessage(
        role="user",
        content="Explain Kubernetes.",
    )

    assert message.role == "user"
    assert message.content == "Explain Kubernetes."


def test_invalid_message_role():
    with pytest.raises(ValidationError):
        ChatMessage(
            role="administrator",
            content="Hello",
        )


def test_empty_message_content():
    with pytest.raises(ValidationError):
        ChatMessage(
            role="user",
            content="",
        )


def test_valid_chat_request():
    request = ChatCompletionRequest(
        model="Qwen3-1.7B",
        messages=[
            ChatMessage(
                role="user",
                content="Explain Kubernetes.",
            )
        ],
    )

    assert request.model == "Qwen3-1.7B"
    assert request.max_tokens == 512
    assert request.temperature == 0.7


def test_empty_messages_list():
    with pytest.raises(ValidationError):
        ChatCompletionRequest(
            model="Qwen3-1.7B",
            messages=[],
        )


def test_max_tokens_out_of_range():
    with pytest.raises(ValidationError):
        ChatCompletionRequest(
            model="Qwen3-1.7B",
            messages=[
                ChatMessage(role="user", content="Hello")
            ],
            max_tokens=0,
        )


def test_temperature_out_of_range():
    with pytest.raises(ValidationError):
        ChatCompletionRequest(
            model="Qwen3-1.7B",
            messages=[
                ChatMessage(role="user", content="Hello")
            ],
            temperature=2.5,
        )
