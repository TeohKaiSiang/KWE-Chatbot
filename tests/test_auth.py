from backend.auth import hash_password, token_hash, verify_password
from backend.db import ChatStore


def test_password_hash_roundtrip():
    encoded = hash_password("StrongPass123")
    assert encoded != "StrongPass123"
    assert verify_password("StrongPass123", encoded)
    assert not verify_password("wrong", encoded)


def test_user_token_lookup_and_revoke(tmp_path):
    store = ChatStore(str(tmp_path / "auth.db"))
    store.create_user("u1", "Test Staff", "staff@example.com", hash_password("StrongPass123"), "WORKER")
    token = "test-token"
    hashed = token_hash(token)
    store.create_auth_token("u1", hashed)
    user = store.get_user_by_token_hash(hashed)
    assert user["email"] == "staff@example.com"
    assert user["role"] == "WORKER"
    store.revoke_auth_token(hashed)
    assert store.get_user_by_token_hash(hashed) is None
