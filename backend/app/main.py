
from fastapi import FastAPI

app = FastAPI(
    title="Secure LLM Gateway",
    description="A secure API gateway for LLM inference.",
    version="0.1.0",
)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": "secure-llm-gateway",
    }
