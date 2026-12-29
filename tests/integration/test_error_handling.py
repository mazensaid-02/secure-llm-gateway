from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.core.exceptions import unexpected_exception_handler


def test_unexpected_exception_returns_safe_error():
    test_app = FastAPI()

    test_app.add_exception_handler(
        Exception,
        unexpected_exception_handler,
    )

    @test_app.get("/trigger-error")
    async def trigger_error():
        raise RuntimeError("Sensitive internal database information")

    client = TestClient(
        test_app,
        raise_server_exceptions=False,
    )

    response = client.get("/trigger-error")

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred.",
        }
    }

    assert "Sensitive internal database information" not in response.text