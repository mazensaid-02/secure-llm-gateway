from fastapi import APIRouter, HTTPException, status

from backend.app.schemas.chat import ChatCompletionRequest

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


@router.post("/completions")
async def create_chat_completion(
    request: ChatCompletionRequest,
):
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="LLM inference integration is not implemented yet.",
    )