"""User document schema (MongoDB collection: users)."""
from datetime import datetime, timezone


class Role:
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    MANAGER = "manager"
    EMPLOYEE = "employee"
    ALL = [SUPER_ADMIN, ADMIN, MANAGER, EMPLOYEE]


class User:
    COLLECTION = "users"

    @staticmethod
    def new(name: str, email: str, password_hash: str, role: str, organization_id) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "name": name,
            "email": email.lower().strip(),
            "password_hash": password_hash,
            "role": role,
            "organization_id": organization_id,
            "is_active": True,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
            "is_deleted": False,
        }
