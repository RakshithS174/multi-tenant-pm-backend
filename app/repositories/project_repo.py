"""Data access layer for projects, always scoped to an organization."""
from datetime import datetime, timezone

from bson import ObjectId

from app.extensions import get_db
from app.models.project import Project


class ProjectRepository:

    def __init__(self):
        self.collection = get_db()[Project.COLLECTION]

    def create(self, data: dict, organization_id, created_by) -> dict:
        doc = Project.new(data, organization_id, created_by)
        result = self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    def find_by_id(self, project_id, organization_id) -> dict:
        if isinstance(project_id, str):
            project_id = ObjectId(project_id)
        return self.collection.find_one({
            "_id": project_id, "organization_id": organization_id, "is_deleted": False,
        })

    def list_by_org(self, organization_id, filters=None, skip=0, limit=20,
                     sort_by="created_at", sort_direction=-1):
        query = {"organization_id": organization_id, "is_deleted": False}
        if filters:
            query.update(filters)
        cursor = self.collection.find(query).sort(sort_by, sort_direction).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def search(self, organization_id, keyword=None, status=None, priority=None,
               date_from=None, date_to=None, skip=0, limit=20,
               sort_by="created_at", sort_direction=-1):
        query = {"organization_id": organization_id, "is_deleted": False}
        if keyword:
            query["$or"] = [
                {"name": {"$regex": keyword, "$options": "i"}},
                {"description": {"$regex": keyword, "$options": "i"}},
            ]
        if status:
            query["status"] = status
        if priority:
            query["priority"] = priority
        if date_from or date_to:
            date_query = {}
            if date_from:
                date_query["$gte"] = date_from
            if date_to:
                date_query["$lte"] = date_to
            query["deadline"] = date_query
        cursor = self.collection.find(query).sort(sort_by, sort_direction).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def update(self, project_id, organization_id, updates: dict) -> dict:
        if isinstance(project_id, str):
            project_id = ObjectId(project_id)
        updates["updated_at"] = datetime.now(timezone.utc)
        self.collection.update_one(
            {"_id": project_id, "organization_id": organization_id},
            {"$set": updates},
        )
        return self.find_by_id(project_id, organization_id)

    def soft_delete(self, project_id, organization_id) -> bool:
        if isinstance(project_id, str):
            project_id = ObjectId(project_id)
        now = datetime.now(timezone.utc)
        result = self.collection.update_one(
            {"_id": project_id, "organization_id": organization_id},
            {"$set": {"is_deleted": True, "deleted_at": now}},
        )
        return result.modified_count > 0

    def count_by_status(self, organization_id, status) -> int:
        return self.collection.count_documents({
            "organization_id": organization_id, "status": status, "is_deleted": False,
        })

    def count_all(self, organization_id) -> int:
        return self.collection.count_documents({
            "organization_id": organization_id, "is_deleted": False,
        })

    def ensure_indexes(self):
        self.collection.create_index([("organization_id", 1), ("is_deleted", 1)])
        self.collection.create_index([("organization_id", 1), ("status", 1)])
        self.collection.create_index([("organization_id", 1), ("priority", 1)])
        self.collection.create_index([("organization_id", 1), ("deadline", 1)])
        self.collection.create_index([("name", "text"), ("description", "text")])
