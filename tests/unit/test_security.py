"""Unit tests for app.utils.security (password hashing, JWT tokens)."""
import pytest

from app.utils.security import (
    hash_password, verify_password, generate_access_token,
    generate_refresh_token, decode_token,
)
from app.utils.exceptions import UnauthorizedError


def test_hash_password_produces_different_hash_each_time():
    h1 = hash_password("MySecret123")
    h2 = hash_password("MySecret123")
    assert h1 != h2


def test_verify_password_success(app):
    with app.app_context():
        hashed = hash_password("MySecret123")
        assert verify_password("MySecret123", hashed) is True


def test_verify_password_failure(app):
    with app.app_context():
        hashed = hash_password("MySecret123")
        assert verify_password("WrongPassword", hashed) is False


def test_generate_and_decode_access_token(app):
    with app.app_context():
        token = generate_access_token("user1", "org1", "admin")
        payload = decode_token(token)
        assert payload["sub"] == "user1"
        assert payload["organization_id"] == "org1"
        assert payload["role"] == "admin"
        assert payload["type"] == "access"


def test_generate_and_decode_refresh_token(app):
    with app.app_context():
        token = generate_refresh_token("user1", "org1", "admin")
        payload = decode_token(token)
        assert payload["type"] == "refresh"


def test_decode_invalid_token_raises(app):
    with app.app_context():
        with pytest.raises(UnauthorizedError):
            decode_token("not-a-real-token")
