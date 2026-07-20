"""Business logic for dashboard/analytics APIs, cached in Redis."""
import json

from app.repositories.project_repo import ProjectRepository
from app.repositories.task_repo import TaskRepository
from app.models.project import ProjectStatus
from app.models.task import TaskStatus
from app.extensions import get_redis

CACHE_TTL_SECONDS = 60


class DashboardService:

    def __init__(self):
        self.project_repo = ProjectRepository()
        self.task_repo = TaskRepository()

    def get_summary(self, organization_id):
        cache_key = f"dashboard:{organization_id}:summary"
        redis_client = get_redis()
        cached = redis_client.get(cache_key)
        if cached:
            return json.loads(cached)

        total_projects = self.project_repo.count_all(organization_id)
        total_tasks = self.task_repo.count_all(organization_id)
        completed_tasks = self.task_repo.count_by_status(organization_id, TaskStatus.DONE)
        pending_tasks = total_tasks - completed_tasks
        overdue_tasks = self.task_repo.count_overdue(organization_id)

        tasks_per_user_raw = self.task_repo.tasks_per_user(organization_id)
        tasks_per_user = [
            {"user_id": item["_id"], "task_count": item["task_count"]} for item in tasks_per_user_raw
        ]

        project_progress = []
        for status in ProjectStatus.ALL:
            project_progress.append({
                "status": status,
                "count": self.project_repo.count_by_status(organization_id, status),
            })

        avg_completion_hours = self.task_repo.average_completion_time_hours(organization_id)

        summary = {
            "total_projects": total_projects,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "pending_tasks": pending_tasks,
            "overdue_tasks": overdue_tasks,
            "tasks_per_user": tasks_per_user,
            "project_progress": project_progress,
            "average_completion_time_hours": round(avg_completion_hours or 0.0, 2),
        }

        redis_client.setex(cache_key, CACHE_TTL_SECONDS, json.dumps(summary))
        return summary
