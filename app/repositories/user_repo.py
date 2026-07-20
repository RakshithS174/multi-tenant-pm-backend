"""Data access layer for users, always scoped to an organization (multi-tenancy)."""
from datetime import datetime, timezone

from bson import ObjectId

from app.extensions import get_db
from app.models.user import User


class UserRepository:

    def __init__(self):
        self.collection = get_db()[User.COLLECTION]

    def create(self, name, email, password_hash, role, organization_id) -> dict:
        doc = User.new(name, email, password_hash, role, organization_id)
        result = self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    def find_by_email_and_org(self, email: str, organization_id) -> dict:
        return self.collection.find_one({
            "email": email.lower().strip(),
            "organization_id": organization_id,
            "is_deleted": False,
        })

    def email_exists_in_org(self, email: str, organization_id) -> bool:
        return self.collection.count_documents({
            "email": email.lower().strip(),
            "organization_id": organization_id,
        }) > 0

    def find_by_id(self, user_id, organization_id=None) -> dict:
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        query = {"_id": user_id, "is_deleted": False}
        if organization_id is not None:
            query["organization_id"] = organization_id
        return self.collection.find_one(query)

    def list_by_org(self, organization_id, filters=None, skip=0, limit=20,
                     sort_by="created_at", sort_direction=-1):
        query = {"organization_id": organization_id, "is_deleted": False}
        if filters:
            query.update(filters)
        cursor = self.collection.find(query).sort(sort_by, sort_direction).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def update(self, user_id, organization_id, updates: dict) -> dict:
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        updates["updated_at"] = datetime.now(timezone.utc)
        self.collection.update_one(
            {"_id": user_id, "organization_id": organization_id},
            {"$set": updates},
        )
        return self.find_by_id(user_id, organization_id)

    def soft_delete(self, user_id, organization_id) -> bool:
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        now = datetime.now(timezone.utc)
        result = self.collection.update_one(
            {"_id": user_id, "organization_id": organization_id},
            {"$set": {"is_deleted": True, "deleted_at": now, "is_active": False}},
        )
        return result.modified_count > 0

    def count_by_role_in_org(self, organization_id, role) -> int:
        return self.collection.count_documents({
            "organization_id": organization_id, "role": role, "is_deleted": False,
        })

    def search(self, organization_id, keyword, skip=0, limit=20,
               sort_by="created_at", sort_direction=-1):
        query = {"organization_id": organization_id, "is_deleted": False}
        if keyword:
            query["$or"] = [
                {"name": {"$regex": keyword, "$options": "i"}},
                {"email": {"$regex": keyword, "$options": "i"}},
            ]
        cursor = self.collection.find(query).sort(sort_by, sort_direction).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def ensure_indexes(self):
        self.collection.create_index([("organization_id", 1), ("email", 1)], unique=True)
        self.collection.create_index([("organization_id", 1), ("is_deleted", 1)])
        self.collection.create_index([("organization_id", 1), ("role", 1)])
