"""Data access layer for organizations."""
from datetime import datetime, timezone

from bson import ObjectId

from app.extensions import get_db
from app.models.organization import Organization


class OrganizationRepository:

    def __init__(self):
        self.collection = get_db()[Organization.COLLECTION]

    def create(self, name: str, slug: str) -> dict:
        doc = Organization.new(name, slug)
        result = self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    def find_by_id(self, org_id) -> dict:
        if isinstance(org_id, str):
            org_id = ObjectId(org_id)
        return self.collection.find_one({"_id": org_id, "is_deleted": False})

    def find_by_slug(self, slug: str) -> dict:
        return self.collection.find_one({"slug": slug, "is_deleted": False})

    def slug_exists(self, slug: str) -> bool:
        return self.collection.count_documents({"slug": slug}) > 0

    def update(self, org_id, updates: dict) -> dict:
        if isinstance(org_id, str):
            org_id = ObjectId(org_id)
        updates["updated_at"] = datetime.now(timezone.utc)
        self.collection.update_one({"_id": org_id}, {"$set": updates})
        return self.find_by_id(org_id)

    def soft_delete(self, org_id) -> bool:
        if isinstance(org_id, str):
            org_id = ObjectId(org_id)
        now = datetime.now(timezone.utc)
        result = self.collection.update_one(
            {"_id": org_id},
            {"$set": {"is_deleted": True, "deleted_at": now, "is_active": False}},
        )
        return result.modified_count > 0

    def ensure_indexes(self):
        self.collection.create_index("slug", unique=True)
        self.collection.create_index("is_deleted")
