"""Notification document schema (MongoDB collection: notifications)."""
from datetime import datetime, timezone


class NotificationType:
    TASK_ASSIGNED = "TASK_ASSIGNED"
    STATUS_CHANGED = "STATUS_CHANGED"
    COMMENT_ADDED = "COMMENT_ADDED"


class Notification:
    COLLECTION = "notifications"

    @staticmethod
    def new(user_id, organization_id, notif_type: str, message: str, entity_type: str, entity_id) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "user_id": user_id,
            "organization_id": organization_id,
            "type": notif_type,
            "message": message,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "is_read": False,
            "created_at": now,
            "read_at": None,
        }
