"""Authentication business logic: register, login, refresh, logout."""
import re
from datetime import timedelta

from flask import current_app

from app.repositories.organization_repo import OrganizationRepository
from app.repositories.user_repo import UserRepository
from app.utils.security import (
    hash_password, verify_password, generate_access_token,
    generate_refresh_token, decode_token,
)
from app.utils.exceptions import ValidationError, UnauthorizedError, ConflictError, NotFoundError
from app.utils.serializers import serialize_doc
from app.models.user import Role
from app.extensions import get_redis
from app.services.activity_log_service import ActivityLogService


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "org"


class AuthService:

    def __init__(self):
        self.org_repo = OrganizationRepository()
        self.user_repo = UserRepository()
        self.activity_service = ActivityLogService()

    def register_organization(self, data: dict) -> dict:
        base_slug = data.get("organization_slug") or _slugify(data["organization_name"])
        slug = base_slug
        suffix = 1
        while self.org_repo.slug_exists(slug):
            suffix += 1
            slug = f"{base_slug}-{suffix}"

        organization = self.org_repo.create(data["organization_name"], slug)

        password_hash = hash_password(data["admin_password"])
        admin_user = self.user_repo.create(
            name=data["admin_name"],
            email=data["admin_email"],
            password_hash=password_hash,
            role=Role.SUPER_ADMIN,
            organization_id=organization["_id"],
        )

        self.activity_service.log(
            user_id=admin_user["_id"], entity_type="organization",
            entity_id=organization["_id"], action="Created Organization",
            organization_id=organization["_id"],
        )

        tokens = self._issue_tokens(admin_user)
        return {
            "organization": serialize_doc(organization),
            "user": self._safe_user(admin_user),
            **tokens,
        }

    def register_user(self, data: dict, organization_id, actor_role: str) -> dict:
        if actor_role not in (Role.SUPER_ADMIN, Role.ADMIN):
            raise UnauthorizedError("Only admins can register new users")

        if self.user_repo.email_exists_in_org(data["email"], organization_id):
            raise ConflictError("A user with this email already exists in the organization")

        password_hash = hash_password(data["password"])
        user = self.user_repo.create(
            name=data["name"], email=data["email"], password_hash=password_hash,
            role=data["role"], organization_id=organization_id,
        )

        self.activity_service.log(
            user_id=user["_id"], entity_type="user", entity_id=user["_id"],
            action="Registered User", organization_id=organization_id,
        )
        return self._safe_user(user)

    def login(self, email: str, password: str, organization_slug: str) -> dict:
        organization = self.org_repo.find_by_slug(organization_slug)
        if not organization:
            raise NotFoundError("Organization not found")

        user = self.user_repo.find_by_email_and_org(email, organization["_id"])
        if not user or not verify_password(password, user["password_hash"]):
            raise UnauthorizedError("Invalid email or password")

        if not user.get("is_active", True):
            raise UnauthorizedError("This user account has been deactivated")

        tokens = self._issue_tokens(user)

        self.activity_service.log(
            user_id=user["_id"], entity_type="user", entity_id=user["_id"],
            action="User Logged In", organization_id=organization["_id"],
        )

        return {
            "user": self._safe_user(user),
            "organization": serialize_doc(organization),
            **tokens,
        }

    def refresh(self, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid token type; refresh token required")

        redis_client = get_redis()
        stored_key = f"refresh:{payload['sub']}:{payload['jti']}"
        stored = redis_client.get(stored_key)
        if not stored:
            raise UnauthorizedError("Refresh token is invalid or has expired")

        user = self.user_repo.find_by_id(payload["sub"], payload["organization_id"])
        if not user or not user.get("is_active", True):
            raise UnauthorizedError("User is no longer active")

        # Rotate: invalidate old refresh token, issue a new pair.
        redis_client.delete(stored_key)
        tokens = self._issue_tokens(user)
        return tokens

    def logout(self, refresh_token: str, access_jti: str = None) -> None:
        payload = decode_token(refresh_token)
        redis_client = get_redis()
        stored_key = f"refresh:{payload['sub']}:{payload['jti']}"
        redis_client.delete(stored_key)

        if access_jti:
            # Blacklist current access token for its remaining lifetime.
            minutes = current_app.config["JWT_ACCESS_TOKEN_EXPIRES_MINUTES"]
            redis_client.setex(f"blacklist:{access_jti}", timedelta(minutes=minutes), "1")

    def _issue_tokens(self, user: dict) -> dict:
        user_id = str(user["_id"])
        org_id = str(user["organization_id"])
        role = user["role"]

        access_token = generate_access_token(user_id, org_id, role)
        refresh_token = generate_refresh_token(user_id, org_id, role)

        refresh_payload = decode_token(refresh_token)
        days = current_app.config["JWT_REFRESH_TOKEN_EXPIRES_DAYS"]
        redis_client = get_redis()
        redis_client.setex(
            f"refresh:{user_id}:{refresh_payload['jti']}",
            timedelta(days=days),
            "1",
        )

        return {"access_token": access_token, "refresh_token": refresh_token}

    @staticmethod
    def _safe_user(user: dict) -> dict:
        safe = serialize_doc(user)
        safe.pop("password_hash", None)
        return safe
