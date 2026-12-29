import hashlib
import hmac
import secrets


def generate_api_key() -> tuple[str, str]:
    secret = secrets.token_urlsafe(32)

    api_key = f"slg_{secret}"

    key_hash = hash_api_key(api_key)

    return api_key, key_hash


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()


def verify_api_key(api_key: str, stored_hash: str) -> bool:
    calculated_hash = hash_api_key(api_key)

    return hmac.compare_digest(
        calculated_hash,
        stored_hash,
    )