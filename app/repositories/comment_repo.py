"""Data access layer for task comments."""
from datetime import datetime, timezone

from bson import ObjectId

from app.extensions import get_db
from app.models.comment import Comment


class CommentRepository:

    def __init__(self):
        self.collection = get_db()[Comment.COLLECTION]

    def create(self, task_id, user_id, content, organization_id) -> dict:
        doc = Comment.new(task_id, user_id, content, organization_id)
        result = self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    def find_by_id(self, comment_id, organization_id) -> dict:
        if isinstance(comment_id, str):
            comment_id = ObjectId(comment_id)
        return self.collection.find_one({
            "_id": comment_id, "organization_id": organization_id, "is_deleted": False,
        })

    def list_by_task(self, task_id, organization_id, skip=0, limit=20):
        query = {"task_id": str(task_id), "organization_id": organization_id, "is_deleted": False}
        cursor = self.collection.find(query).sort("timestamp", 1).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def update(self, comment_id, organization_id, content) -> dict:
        if isinstance(comment_id, str):
            comment_id = ObjectId(comment_id)
        now = datetime.now(timezone.utc)
        self.collection.update_one(
            {"_id": comment_id, "organization_id": organization_id},
            {"$set": {"content": content, "edited_timestamp": now, "updated_at": now}},
        )
        return self.find_by_id(comment_id, organization_id)

    def soft_delete(self, comment_id, organization_id) -> bool:
        if isinstance(comment_id, str):
            comment_id = ObjectId(comment_id)
        now = datetime.now(timezone.utc)
        result = self.collection.update_one(
            {"_id": comment_id, "organization_id": organization_id},
            {"$set": {"is_deleted": True, "deleted_at": now}},
        )
        return result.modified_count > 0

    def ensure_indexes(self):
        self.collection.create_index([("organization_id", 1), ("task_id", 1)])
        self.collection.create_index([("organization_id", 1), ("is_deleted", 1)])
