from fastapi.testclient import TestClient

from backend.app.core.security import generate_api_key
from backend.app.db.database import SessionLocal
from backend.app.db.models import APIKey, Client
from backend.app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_chat_endpoint_returns_llm_completion():
    db = SessionLocal()

    try:
        client_record = Client(
            name="integration-test-client",
        )

        db.add(client_record)
        db.flush()

        api_key, key_hash = generate_api_key()

        api_key_record = APIKey(
            client_id=client_record.id,
            key_hash=key_hash,
        )

        db.add(api_key_record)
        db.commit()

        with TestClient(app) as inference_client:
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
        assert len(data["choices"]) >= 1
        assert data["choices"][0]["message"]["role"] == "assistant"
        assert data["choices"][0]["message"]["content"]
        assert data["choices"][0]["finish_reason"] in ("stop", "length")
        assert data["usage"]["total_tokens"] > 0

    finally:
        if "api_key_record" in locals() and api_key_record.id is not None:
            db.delete(api_key_record)

        if "client_record" in locals() and client_record.id is not None:
            db.delete(client_record)

        db.commit()
        db.close()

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


def test_chat_endpoint_rejects_invalid_api_key():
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


def test_chat_endpoint_rejects_revoked_api_key():
    db = SessionLocal()

    try:
        client_record = Client(
            name="revoked-key-test-client",
        )

        db.add(client_record)
        db.flush()

        api_key, key_hash = generate_api_key()

        api_key_record = APIKey(
            client_id=client_record.id,
            key_hash=key_hash,
            is_active=False,
        )

        db.add(api_key_record)
        db.commit()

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

    finally:
        if "api_key_record" in locals() and api_key_record.id is not None:
            db.delete(api_key_record)

        if "client_record" in locals() and client_record.id is not None:
            db.delete(client_record)

        db.commit()
        db.close()