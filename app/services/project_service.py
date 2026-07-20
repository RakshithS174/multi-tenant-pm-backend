"""Business logic for project management."""
from app.repositories.project_repo import ProjectRepository
from app.utils.exceptions import NotFoundError, ForbiddenError
from app.utils.serializers import serialize_doc, serialize_list
from app.utils.pagination import build_pagination_meta
from app.services.activity_log_service import ActivityLogService
from app.services.notification_service import NotificationService
from app.models.user import Role
from app.extensions import get_redis


class ProjectService:

    def __init__(self):
        self.repo = ProjectRepository()
        self.activity_service = ActivityLogService()
        self.notification_service = NotificationService()

    def create_project(self, data, organization_id, actor_id):
        project = self.repo.create(data, organization_id, actor_id)

        self.activity_service.log(
            user_id=actor_id, entity_type="project", entity_id=project["_id"],
            action="Created Project", organization_id=organization_id,
            new_value={"name": project["name"], "status": project["status"]},
        )

        for member_id in project.get("assigned_members", []):
            self.notification_service.notify(
                member_id, organization_id, "TASK_ASSIGNED",
                f"You were added to project '{project['name']}'", "project", project["_id"],
            )

        self._invalidate_cache(organization_id)
        return serialize_doc(project)

    def get_project(self, project_id, organization_id):
        project = self.repo.find_by_id(project_id, organization_id)
        if not project:
            raise NotFoundError("Project not found")
        return serialize_doc(project)

    def list_projects(self, organization_id, pagination, filters=None):
        projects, total = self.repo.list_by_org(
            organization_id, filters=filters, skip=pagination["skip"],
            limit=pagination["page_size"], sort_by=pagination["sort_by"],
            sort_direction=pagination["sort_direction"],
        )
        return serialize_list(projects), build_pagination_meta(
            total, pagination["page"], pagination["page_size"]
        )

    def search_projects(self, organization_id, pagination, status=None, priority=None,
                         date_from=None, date_to=None):
        projects, total = self.repo.search(
            organization_id, keyword=pagination["keyword"], status=status, priority=priority,
            date_from=date_from, date_to=date_to, skip=pagination["skip"],
            limit=pagination["page_size"], sort_by=pagination["sort_by"],
            sort_direction=pagination["sort_direction"],
        )
        return serialize_list(projects), build_pagination_meta(
            total, pagination["page"], pagination["page_size"]
        )

    def update_project(self, project_id, organization_id, updates, actor_id, actor_role):
        existing = self.repo.find_by_id(project_id, organization_id)
        if not existing:
            raise NotFoundError("Project not found")

        self._assert_can_modify(existing, actor_id, actor_role)

        old_status = existing.get("status")
        updated = self.repo.update(project_id, organization_id, updates)

        self.activity_service.log(
            user_id=actor_id, entity_type="project", entity_id=project_id,
            action="Updated Project", organization_id=organization_id,
            old_value=serialize_doc(existing), new_value=updates,
        )

        if "status" in updates and updates["status"] != old_status:
            for member_id in updated.get("assigned_members", []):
                self.notification_service.notify_status_changed(
                    member_id, organization_id, "project", updated["name"], updates["status"]
                )

        self._invalidate_cache(organization_id)
        return serialize_doc(updated)

    def delete_project(self, project_id, organization_id, actor_id, actor_role):
        existing = self.repo.find_by_id(project_id, organization_id)
        if not existing:
            raise NotFoundError("Project not found")

        self._assert_can_modify(existing, actor_id, actor_role)

        self.repo.soft_delete(project_id, organization_id)
        self.activity_service.log(
            user_id=actor_id, entity_type="project", entity_id=project_id,
            action="Deleted Project", organization_id=organization_id,
        )
        self._invalidate_cache(organization_id)
        return True

    @staticmethod
    def _assert_can_modify(project, actor_id, actor_role):
        if actor_role in (Role.SUPER_ADMIN, Role.ADMIN):
            return
        if actor_role == Role.MANAGER and str(project.get("created_by")) == str(actor_id):
            return
        raise ForbiddenError("You are not permitted to modify this project")

    @staticmethod
    def _invalidate_cache(organization_id):
        try:
            redis_client = get_redis()
            for key in redis_client.scan_iter(match=f"cache:{organization_id}:*"):
                redis_client.delete(key)
        except Exception:
            pass
