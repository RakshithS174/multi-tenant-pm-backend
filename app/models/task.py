"""Task document schema (MongoDB collection: tasks)."""
from datetime import datetime, timezone


class TaskStatus:
    TODO = "Todo"
    IN_PROGRESS = "In Progress"
    REVIEW = "Review"
    DONE = "Done"
    ALL = [TODO, IN_PROGRESS, REVIEW, DONE]


class Task:
    COLLECTION = "tasks"

    @staticmethod
    def new(data: dict, organization_id, reporter) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "project_id": data["project_id"],
            "title": data["title"],
            "description": data.get("description", ""),
            "due_date": data.get("due_date"),
            "status": data.get("status", TaskStatus.TODO),
            "assignee": data.get("assignee"),
            "reporter": reporter,
            "priority": data.get("priority", "Medium"),
            "estimated_hours": data.get("estimated_hours", 0.0),
            "actual_hours": data.get("actual_hours", 0.0),
            "organization_id": organization_id,
            "created_at": now,
            "updated_at": now,
            "completed_at": None,
            "deleted_at": None,
            "is_deleted": False,
        }
