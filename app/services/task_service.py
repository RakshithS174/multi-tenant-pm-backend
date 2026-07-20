"""Business logic for task management."""
from app.repositories.task_repo import TaskRepository
from app.repositories.project_repo import ProjectRepository
from app.utils.exceptions import NotFoundError, ForbiddenError, ValidationError
from app.utils.serializers import serialize_doc, serialize_list
from app.utils.pagination import build_pagination_meta
from app.services.activity_log_service import ActivityLogService
from app.services.notification_service import NotificationService
from app.models.user import Role
from app.extensions import get_redis


class TaskService:

    def __init__(self):
        self.repo = TaskRepository()
        self.project_repo = ProjectRepository()
        self.activity_service = ActivityLogService()
        self.notification_service = NotificationService()

    def create_task(self, data, organization_id, actor_id):
        project = self.project_repo.find_by_id(data["project_id"], organization_id)
        if not project:
            raise ValidationError("The specified project does not exist in this organization")

        task = self.repo.create(data, organization_id, actor_id)

        self.activity_service.log(
            user_id=actor_id, entity_type="task", entity_id=task["_id"],
            action="Created Task", organization_id=organization_id,
            new_value={"title": task["title"], "status": task["status"]},
        )

        if task.get("assignee"):
            self.notification_service.notify_task_assigned(task["assignee"], organization_id, task)
            self.activity_service.log(
                user_id=actor_id, entity_type="task", entity_id=task["_id"],
                action="Assigned Task", organization_id=organization_id,
                new_value={"assignee": task["assignee"]},
            )

        self._invalidate_cache(organization_id)
        return serialize_doc(task)

    def get_task(self, task_id, organization_id):
        task = self.repo.find_by_id(task_id, organization_id)
        if not task:
            raise NotFoundError("Task not found")
        return serialize_doc(task)

    def list_tasks_by_project(self, project_id, organization_id, pagination):
        tasks, total = self.repo.list_by_project(
            project_id, organization_id, skip=pagination["skip"],
            limit=pagination["page_size"], sort_by=pagination["sort_by"],
            sort_direction=pagination["sort_direction"],
        )
        return serialize_list(tasks), build_pagination_meta(
            total, pagination["page"], pagination["page_size"]
        )

    def search_tasks(self, organization_id, pagination, status=None, priority=None,
                      assignee=None, date_from=None, date_to=None):
        tasks, total = self.repo.search(
            organization_id, keyword=pagination["keyword"], status=status, priority=priority,
            assignee=assignee, date_from=date_from, date_to=date_to, skip=pagination["skip"],
            limit=pagination["page_size"], sort_by=pagination["sort_by"],
            sort_direction=pagination["sort_direction"],
        )
        return serialize_list(tasks), build_pagination_meta(
            total, pagination["page"], pagination["page_size"]
        )

    def update_task(self, task_id, organization_id, updates, actor_id, actor_role):
        existing = self.repo.find_by_id(task_id, organization_id)
        if not existing:
            raise NotFoundError("Task not found")

        self._assert_can_modify(existing, actor_id, actor_role)

        old_status = existing.get("status")
        old_assignee = existing.get("assignee")

        updated = self.repo.update(task_id, organization_id, updates)

        self.activity_service.log(
            user_id=actor_id, entity_type="task", entity_id=task_id,
            action="Updated Task", organization_id=organization_id,
            old_value=serialize_doc(existing), new_value=updates,
        )

        if "status" in updates and updates["status"] != old_status:
            self.activity_service.log(
                user_id=actor_id, entity_type="task", entity_id=task_id,
                action="Updated Status", organization_id=organization_id,
                old_value={"status": old_status}, new_value={"status": updates["status"]},
            )
            notify_target = updated.get("assignee")
            if notify_target:
                self.notification_service.notify_status_changed(
                    notify_target, organization_id, "task", updated["title"], updates["status"]
                )

        if "assignee" in updates and updates["assignee"] != old_assignee and updates["assignee"]:
            self.activity_service.log(
                user_id=actor_id, entity_type="task", entity_id=task_id,
                action="Assigned Task", organization_id=organization_id,
                old_value={"assignee": old_assignee}, new_value={"assignee": updates["assignee"]},
            )
            self.notification_service.notify_task_assigned(updates["assignee"], organization_id, updated)

        self._invalidate_cache(organization_id)
        return serialize_doc(updated)

    def delete_task(self, task_id, organization_id, actor_id, actor_role):
        existing = self.repo.find_by_id(task_id, organization_id)
        if not existing:
            raise NotFoundError("Task not found")

        self._assert_can_modify(existing, actor_id, actor_role)

        self.repo.soft_delete(task_id, organization_id)
        self.activity_service.log(
            user_id=actor_id, entity_type="task", entity_id=task_id,
            action="Deleted Task", organization_id=organization_id,
        )
        self._invalidate_cache(organization_id)
        return True

    @staticmethod
    def _assert_can_modify(task, actor_id, actor_role):
        if actor_role in (Role.SUPER_ADMIN, Role.ADMIN, Role.MANAGER):
            return
        if actor_role == Role.EMPLOYEE and str(task.get("assignee")) == str(actor_id):
            return
        raise ForbiddenError("You are not permitted to modify this task")

    @staticmethod
    def _invalidate_cache(organization_id):
        try:
            redis_client = get_redis()
            for key in redis_client.scan_iter(match=f"cache:{organization_id}:*"):
                redis_client.delete(key)
        except Exception:
            pass
