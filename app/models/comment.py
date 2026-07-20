"""Comment document schema (MongoDB collection: comments)."""
from datetime import datetime, timezone


class Comment:
    COLLECTION = "comments"

    @staticmethod
    def new(task_id, user_id, content: str, organization_id) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "task_id": task_id,
            "user": user_id,
            "content": content,
            "timestamp": now,
            "edited_timestamp": None,
            "organization_id": organization_id,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
            "is_deleted": False,
        }
