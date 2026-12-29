from backend.app.core.security import (
    generate_api_key,
    hash_api_key,
    verify_api_key,
)


def test_generate_api_key():
    api_key, key_hash = generate_api_key()

    assert api_key.startswith("slg_")
    assert len(key_hash) == 64


def test_generated_api_keys_are_unique():
    first_key, _ = generate_api_key()
    second_key, _ = generate_api_key()

    assert first_key != second_key


def test_verify_valid_api_key():
    api_key, key_hash = generate_api_key()

    assert verify_api_key(api_key, key_hash)


def test_verify_invalid_api_key():
    _, key_hash = generate_api_key()

    assert not verify_api_key("slg_invalid-key", key_hash)


def test_hash_api_key_is_deterministic():
    api_key = "slg_example-secret"

    first_hash = hash_api_key(api_key)
    second_hash = hash_api_key(api_key)

    assert first_hash == second_hash