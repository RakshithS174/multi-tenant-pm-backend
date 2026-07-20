"""Data access layer for tasks, always scoped to an organization."""
from datetime import datetime, timezone

from bson import ObjectId

from app.extensions import get_db
from app.models.task import Task, TaskStatus


class TaskRepository:

    def __init__(self):
        self.collection = get_db()[Task.COLLECTION]

    def create(self, data: dict, organization_id, reporter) -> dict:
        doc = Task.new(data, organization_id, reporter)
        result = self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    def find_by_id(self, task_id, organization_id) -> dict:
        if isinstance(task_id, str):
            task_id = ObjectId(task_id)
        return self.collection.find_one({
            "_id": task_id, "organization_id": organization_id, "is_deleted": False,
        })

    def list_by_project(self, project_id, organization_id, skip=0, limit=20,
                         sort_by="created_at", sort_direction=-1):
        query = {"project_id": str(project_id), "organization_id": organization_id, "is_deleted": False}
        cursor = self.collection.find(query).sort(sort_by, sort_direction).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def search(self, organization_id, keyword=None, status=None, priority=None,
               assignee=None, date_from=None, date_to=None, skip=0, limit=20,
               sort_by="created_at", sort_direction=-1):
        query = {"organization_id": organization_id, "is_deleted": False}
        if keyword:
            query["$or"] = [
                {"title": {"$regex": keyword, "$options": "i"}},
                {"description": {"$regex": keyword, "$options": "i"}},
            ]
        if status:
            query["status"] = status
        if priority:
            query["priority"] = priority
        if assignee:
            query["assignee"] = assignee
        if date_from or date_to:
            date_query = {}
            if date_from:
                date_query["$gte"] = date_from
            if date_to:
                date_query["$lte"] = date_to
            query["due_date"] = date_query
        cursor = self.collection.find(query).sort(sort_by, sort_direction).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def update(self, task_id, organization_id, updates: dict) -> dict:
        if isinstance(task_id, str):
            task_id = ObjectId(task_id)
        updates["updated_at"] = datetime.now(timezone.utc)
        if updates.get("status") == TaskStatus.DONE:
            updates["completed_at"] = datetime.now(timezone.utc)
        self.collection.update_one(
            {"_id": task_id, "organization_id": organization_id},
            {"$set": updates},
        )
        return self.find_by_id(task_id, organization_id)

    def soft_delete(self, task_id, organization_id) -> bool:
        if isinstance(task_id, str):
            task_id = ObjectId(task_id)
        now = datetime.now(timezone.utc)
        result = self.collection.update_one(
            {"_id": task_id, "organization_id": organization_id},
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

    def count_overdue(self, organization_id) -> int:
        now = datetime.now(timezone.utc)
        return self.collection.count_documents({
            "organization_id": organization_id,
            "is_deleted": False,
            "status": {"$ne": TaskStatus.DONE},
            "due_date": {"$lt": now},
        })

    def tasks_per_user(self, organization_id) -> list:
        pipeline = [
            {"$match": {"organization_id": organization_id, "is_deleted": False, "assignee": {"$ne": None}}},
            {"$group": {"_id": "$assignee", "task_count": {"$sum": 1}}},
            {"$sort": {"task_count": -1}},
        ]
        return list(self.collection.aggregate(pipeline))

    def average_completion_time_hours(self, organization_id):
        pipeline = [
            {"$match": {
                "organization_id": organization_id, "is_deleted": False,
                "status": TaskStatus.DONE, "completed_at": {"$ne": None},
            }},
            {"$project": {
                "duration_hours": {
                    "$divide": [
                        {"$subtract": ["$completed_at", "$created_at"]},
                        1000 * 60 * 60,
                    ]
                }
            }},
            {"$group": {"_id": None, "avg_hours": {"$avg": "$duration_hours"}}},
        ]
        result = list(self.collection.aggregate(pipeline))
        return result[0]["avg_hours"] if result else 0.0

    def ensure_indexes(self):
        self.collection.create_index([("organization_id", 1), ("is_deleted", 1)])
        self.collection.create_index([("organization_id", 1), ("project_id", 1)])
        self.collection.create_index([("organization_id", 1), ("status", 1)])
        self.collection.create_index([("organization_id", 1), ("assignee", 1)])
        self.collection.create_index([("organization_id", 1), ("due_date", 1)])
        self.collection.create_index([("title", "text"), ("description", "text")])
