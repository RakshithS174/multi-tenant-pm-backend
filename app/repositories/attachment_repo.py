"""Data access layer for file attachments."""
from datetime import datetime, timezone

from bson import ObjectId

from app.extensions import get_db
from app.models.attachment import Attachment


class AttachmentRepository:

    def __init__(self):
        self.collection = get_db()[Attachment.COLLECTION]

    def create(self, entity_type, entity_id, file_meta, uploaded_by, organization_id) -> dict:
        doc = Attachment.new(entity_type, entity_id, file_meta, uploaded_by, organization_id)
        result = self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    def find_by_id(self, attachment_id, organization_id) -> dict:
        if isinstance(attachment_id, str):
            attachment_id = ObjectId(attachment_id)
        return self.collection.find_one({
            "_id": attachment_id, "organization_id": organization_id, "is_deleted": False,
        })

    def list_by_entity(self, entity_type, entity_id, organization_id, skip=0, limit=20):
        query = {
            "entity_type": entity_type, "entity_id": str(entity_id),
            "organization_id": organization_id, "is_deleted": False,
        }
        cursor = self.collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def soft_delete(self, attachment_id, organization_id) -> bool:
        if isinstance(attachment_id, str):
            attachment_id = ObjectId(attachment_id)
        now = datetime.now(timezone.utc)
        result = self.collection.update_one(
            {"_id": attachment_id, "organization_id": organization_id},
            {"$set": {"is_deleted": True, "deleted_at": now}},
        )
        return result.modified_count > 0

    def ensure_indexes(self):
        self.collection.create_index([("organization_id", 1), ("entity_type", 1), ("entity_id", 1)])
