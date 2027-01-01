from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.security import generate_api_key
from backend.app.db.models import APIKey, Client
from backend.app.main import app

client = TestClient(app)


class FakeLLMClient:
    async def count_chat_tokens(
        self,
        messages: list[dict[str, str]],
        model: str,
    ) -> int:
        return 10

    async def create_chat_completion(
        self,
        payload: dict,
    ) -> dict:
        return {
            "id": "chatcmpl-test-123",
            "object": "chat.completion",
            "created": 1700000000,
            "model": payload["model"],
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "Kubernetes manages containerized applications.",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 12,
                "total_tokens": 22,
            },
        }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_chat_endpoint_returns_llm_completion(db_session: Session):
    client_record = Client(
        name="integration-test-client",
    )

    db_session.add(client_record)
    db_session.flush()

    api_key, key_hash = generate_api_key()

    api_key_record = APIKey(
        client_id=client_record.id,
        key_hash=key_hash,
    )

    db_session.add(api_key_record)
    db_session.commit()

    with TestClient(app) as inference_client:
        inference_client.app.state.llm_client = FakeLLMClient()

        response = inference_client.post(
            "/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
            },
            json={
                "model": "Qwen3-1.7B",
                "messages": [
                    {
                        "role": "user",
                        "content": "Explain Kubernetes in simple words.",
                    }
                ],
                "max_tokens": 200,
                "temperature": 0.7,
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["object"] == "chat.completion"
    assert len(data["choices"]) == 1
    assert data["choices"][0]["message"]["role"] == "assistant"
    assert data["choices"][0]["message"]["content"]
    assert data["choices"][0]["finish_reason"] == "stop"
    assert data["usage"]["total_tokens"] == 22


def test_chat_endpoint_is_documented():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/chat/completions" in response.json()["paths"]


def test_chat_endpoint_rejects_missing_api_key():
    response = client.post(
        "/api/v1/chat/completions",
        json={
            "model": "Qwen3-1.7B",
            "messages": [
                {
                    "role": "user",
                    "content": "Hello.",
                }
            ],
        },
    )

    assert response.status_code == 401


def test_chat_endpoint_rejects_invalid_api_key(db_session: Session):
    response = client.post(
        "/api/v1/chat/completions",
        headers={
            "Authorization": "Bearer slg_invalid-test-key",
        },
        json={
            "model": "Qwen3-1.7B",
            "messages": [
                {
                    "role": "user",
                    "content": "Hello.",
                }
            ],
        },
    )

    assert response.status_code == 401


def test_chat_endpoint_rejects_revoked_api_key(db_session: Session):
    client_record = Client(
        name="revoked-key-test-client",
    )

    db_session.add(client_record)
    db_session.flush()

    api_key, key_hash = generate_api_key()

    api_key_record = APIKey(
        client_id=client_record.id,
        key_hash=key_hash,
        is_active=False,
    )

    db_session.add(api_key_record)
    db_session.commit()

    response = client.post(
        "/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
        },
        json={
            "model": "Qwen3-1.7B",
            "messages": [
                {
                    "role": "user",
                    "content": "Hello.",
                }
            ],
        },
    )

    assert response.status_code == 401