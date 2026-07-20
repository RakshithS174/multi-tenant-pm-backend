"""Organization document schema (MongoDB collection: organizations)."""
from datetime import datetime, timezone


class Organization:
    COLLECTION = "organizations"

    @staticmethod
    def new(name: str, slug: str) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "name": name,
            "slug": slug,
            "is_active": True,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
            "is_deleted": False,
        }
