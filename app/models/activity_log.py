"""Activity log document schema (MongoDB collection: activity_logs)."""
from datetime import datetime, timezone


class ActivityLog:
    COLLECTION = "activity_logs"

    @staticmethod
    def new(user_id, entity_type: str, entity_id, action: str, organization_id,
            old_value=None, new_value=None) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "user": user_id,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "action": action,
            "old_value": old_value,
            "new_value": new_value,
            "organization_id": organization_id,
            "timestamp": now,
        }
