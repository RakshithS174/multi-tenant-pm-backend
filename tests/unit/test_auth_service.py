"""Unit tests for app.services.auth_service.AuthService."""
import pytest

from app.services.auth_service import AuthService
from app.utils.exceptions import UnauthorizedError, ConflictError, NotFoundError


@pytest.fixture()
def auth_service(app):
    with app.app_context():
        yield AuthService()


def test_register_organization_creates_org_and_admin(app, auth_service):
    with app.app_context():
        result = auth_service.register_organization({
            "organization_name": "Acme Corp",
            "organization_slug": "acme",
            "admin_name": "Alice",
            "admin_email": "alice@acme.com",
            "admin_password": "SuperSecret123",
        })
        assert result["organization"]["slug"] == "acme"
        assert result["user"]["role"] == "super_admin"
        assert "password_hash" not in result["user"]
        assert result["access_token"]
        assert result["refresh_token"]


def test_register_organization_generates_unique_slug_on_collision(app, auth_service):
    with app.app_context():
        auth_service.register_organization({
            "organization_name": "Acme Corp", "organization_slug": "acme",
            "admin_name": "Alice", "admin_email": "alice@acme.com",
            "admin_password": "SuperSecret123",
        })
        result2 = auth_service.register_organization({
            "organization_name": "Acme Corp 2", "organization_slug": "acme",
            "admin_name": "Bob", "admin_email": "bob@acme2.com",
            "admin_password": "SuperSecret123",
        })
        assert result2["organization"]["slug"] != "acme"


def test_login_with_wrong_password_raises_unauthorized(app, auth_service):
    with app.app_context():
        auth_service.register_organization({
            "organization_name": "Acme Corp", "organization_slug": "acme",
            "admin_name": "Alice", "admin_email": "alice@acme.com",
            "admin_password": "SuperSecret123",
        })
        with pytest.raises(UnauthorizedError):
            auth_service.login("alice@acme.com", "WrongPassword", "acme")


def test_login_with_unknown_org_raises_not_found(app, auth_service):
    with app.app_context():
        with pytest.raises(NotFoundError):
            auth_service.login("alice@acme.com", "SuperSecret123", "does-not-exist")


def test_register_user_duplicate_email_raises_conflict(app, auth_service):
    with app.app_context():
        org_result = auth_service.register_organization({
            "organization_name": "Acme Corp", "organization_slug": "acme",
            "admin_name": "Alice", "admin_email": "alice@acme.com",
            "admin_password": "SuperSecret123",
        })
        org_id = org_result["organization"]["id"]
        auth_service.register_user(
            {"name": "Bob", "email": "bob@acme.com", "password": "SuperSecret123", "role": "employee"},
            org_id, "super_admin",
        )
        with pytest.raises(ConflictError):
            auth_service.register_user(
                {"name": "Bob2", "email": "bob@acme.com", "password": "SuperSecret123", "role": "employee"},
                org_id, "super_admin",
            )


def test_refresh_token_rotation(app, auth_service):
    with app.app_context():
        org_result = auth_service.register_organization({
            "organization_name": "Acme Corp", "organization_slug": "acme",
            "admin_name": "Alice", "admin_email": "alice@acme.com",
            "admin_password": "SuperSecret123",
        })
        old_refresh = org_result["refresh_token"]
        new_tokens = auth_service.refresh(old_refresh)
        assert new_tokens["access_token"] != org_result["access_token"]

        # Old refresh token should now be invalid (rotated out).
        with pytest.raises(UnauthorizedError):
            auth_service.refresh(old_refresh)
