from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.security import hash_api_key, verify_api_key
from backend.app.db.database import get_db
from backend.app.db.models import APIKey, Client


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_client(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    db: Annotated[Session, Depends(get_db)],
) -> Client:

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    api_key = credentials.credentials

    key_hash = hash_api_key(api_key)

    statement = (
        select(APIKey, Client)
        .join(Client, APIKey.client_id == Client.id)
        .where(APIKey.key_hash == key_hash)
    )

    result = db.execute(statement).one_or_none()

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    stored_api_key, client = result

    if not verify_api_key(api_key, stored_api_key.key_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not stored_api_key.is_active or not client.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key or client is inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return client