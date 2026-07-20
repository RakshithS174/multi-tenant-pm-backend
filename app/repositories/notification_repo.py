"""Data access layer for notifications."""
from datetime import datetime, timezone

from bson import ObjectId

from app.extensions import get_db
from app.models.notification import Notification


class NotificationRepository:

    def __init__(self):
        self.collection = get_db()[Notification.COLLECTION]

    def create(self, user_id, organization_id, notif_type, message, entity_type, entity_id) -> dict:
        doc = Notification.new(user_id, organization_id, notif_type, message, entity_type, entity_id)
        result = self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    def list_by_user(self, user_id, organization_id, is_read=None, skip=0, limit=20):
        query = {"user_id": str(user_id), "organization_id": organization_id}
        if is_read is not None:
            query["is_read"] = is_read
        cursor = self.collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def mark_read(self, notification_id, user_id, organization_id) -> bool:
        if isinstance(notification_id, str):
            notification_id = ObjectId(notification_id)
        result = self.collection.update_one(
            {"_id": notification_id, "user_id": str(user_id), "organization_id": organization_id},
            {"$set": {"is_read": True, "read_at": datetime.now(timezone.utc)}},
        )
        return result.modified_count > 0

    def mark_all_read(self, user_id, organization_id) -> int:
        result = self.collection.update_many(
            {"user_id": str(user_id), "organization_id": organization_id, "is_read": False},
            {"$set": {"is_read": True, "read_at": datetime.now(timezone.utc)}},
        )
        return result.modified_count

    def unread_count(self, user_id, organization_id) -> int:
        return self.collection.count_documents({
            "user_id": str(user_id), "organization_id": organization_id, "is_read": False,
        })

    def ensure_indexes(self):
        self.collection.create_index([("organization_id", 1), ("user_id", 1), ("is_read", 1)])
        self.collection.create_index([("organization_id", 1), ("created_at", -1)])
