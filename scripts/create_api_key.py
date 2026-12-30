from sqlalchemy import select

from backend.app.core.security import generate_api_key
from backend.app.db.database import SessionLocal
from backend.app.db.models import APIKey, Client


def create_api_key(client_name: str) -> str:
    client_name = client_name.strip()

    if not client_name:
        raise ValueError("Client name cannot be empty.")

    db = SessionLocal()
    try:
        statement = select(Client).where(
            Client.name == client_name
        )

        client = db.execute(statement).scalar_one_or_none()

        if client is None:
            client = Client(name=client_name)

            db.add(client)
            db.flush()

        api_key, key_hash = generate_api_key()

        new_api_key = APIKey(
            client_id=client.id,
            key_hash=key_hash,
        )

        db.add(new_api_key)

        db.commit()

        return api_key

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    name = input("Enter client name: ").strip()

    if not name:
        raise SystemExit("Client name cannot be empty.")
    api_key = create_api_key(name)
    print("\nAPI key created successfully.")
    print(f"Client: {name}")
    print(f"API key: {api_key}")
    print("\nStore this key securely. It cannot be retrieved later.")