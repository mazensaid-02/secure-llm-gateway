from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_chat_endpoint_returns_501():
    response = client.post(
        "/api/v1/chat/completions",
        json={
            "model": "Qwen3-1.7B",
            "messages": [
                {
                    "role": "user",
                    "content": "Explain Kubernetes.",
                }
            ],
        },
    )

    assert response.status_code == 501
    assert response.json()["detail"] == (
        "LLM inference integration is not implemented yet."
    )


def test_chat_endpoint_rejects_invalid_request():
    response = client.post(
        "/api/v1/chat/completions",
        json={
            "model": "Qwen3-1.7B",
            "messages": [
                {
                    "role": "administrator",
                    "content": "",
                }
            ],
            "max_tokens": 5000,
        },
    )

    assert response.status_code == 422


def test_chat_endpoint_is_documented():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/chat/completions" in response.json()["paths"]