from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_chat_endpoint_returns_standardized_http_error():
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
    assert response.json() == {
        "error": {
            "code": "HTTP_501",
            "message": "LLM inference integration is not implemented yet.",
        }
    }


def test_chat_endpoint_returns_standardized_validation_error():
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

    data = response.json()

    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert data["error"]["message"] == "Request validation failed."

    details = data["error"]["details"]

    assert len(details) == 3

    locations = [issue["location"] for issue in details]

    assert ["body", "messages", 0, "role"] in locations
    assert ["body", "messages", 0, "content"] in locations
    assert ["body", "max_tokens"] in locations


def test_chat_endpoint_is_documented():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/chat/completions" in response.json()["paths"]