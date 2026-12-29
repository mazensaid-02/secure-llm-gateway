from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"



def test_chat_endpoint_returns_llm_completion():
    with TestClient(app) as inference_client:
        response = inference_client.post(
            "/api/v1/chat/completions",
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


def test_chat_endpoint_is_documented():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/chat/completions" in response.json()["paths"]