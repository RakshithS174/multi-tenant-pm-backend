"""Project document schema (MongoDB collection: projects)."""
from datetime import datetime, timezone


class ProjectStatus:
    PLANNING = "Planning"
    ACTIVE = "Active"
    ON_HOLD = "On Hold"
    COMPLETED = "Completed"
    ALL = [PLANNING, ACTIVE, ON_HOLD, COMPLETED]


class Priority:
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"
    ALL = [LOW, MEDIUM, HIGH, CRITICAL]


class Project:
    COLLECTION = "projects"

    @staticmethod
    def new(data: dict, organization_id, created_by) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "name": data["name"],
            "description": data.get("description", ""),
            "status": data.get("status", ProjectStatus.PLANNING),
            "deadline": data.get("deadline"),
            "priority": data.get("priority", Priority.MEDIUM),
            "created_by": created_by,
            "assigned_members": data.get("assigned_members", []),
            "organization_id": organization_id,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
            "is_deleted": False,
        }
