

from __future__ import annotations

import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-with-at-least-32-characters!!")
os.environ.setdefault(
    "ENCRYPTION_KEY", "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
)
os.environ.setdefault("APP_ENV", "test")

def test_encrypt_decrypt_roundtrip() -> None:
    from app.core.security import decrypt_secret, encrypt_secret

    plain = "super-secret-db-password"
    token = encrypt_secret(plain)
    assert token != plain
    assert decrypt_secret(token) == plain

def test_password_hash_verify() -> None:
    from app.core.security import hash_password, verify_password

    hashed = hash_password("Admin123!")
    assert verify_password("Admin123!", hashed)
    assert not verify_password("wrong", hashed)

def test_jwt_roundtrip() -> None:
    from app.core.security import create_access_token, decode_token

    token = create_access_token("11111111-1111-1111-1111-111111111111", role="ADMIN")
    payload = decode_token(token)
    assert payload["role"] == "ADMIN"
    assert payload["type"] == "access"

def test_sensitive_email_column() -> None:
    from app.security.sensitivity import detect_column_sensitivity

    hit = detect_column_sensitivity("user_email")
    assert hit is not None
    assert hit.sensitivity_type.value == "EMAIL"

def test_sensitive_iban_column() -> None:
    from app.security.sensitivity import detect_column_sensitivity

    hit = detect_column_sensitivity("iban")
    assert hit is not None
    assert hit.sensitivity_type.value == "IBAN"

def test_mask_value() -> None:
    from app.security.sensitivity import mask_value

    assert mask_value("alice@example.com", "EMAIL") == "a***@example.com"
