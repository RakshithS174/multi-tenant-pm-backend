"""Business logic for user management within an organization (multi-tenant)."""
from app.repositories.user_repo import UserRepository
from app.utils.exceptions import NotFoundError, ForbiddenError
from app.utils.serializers import serialize_doc, serialize_list
from app.utils.pagination import build_pagination_meta
from app.services.activity_log_service import ActivityLogService
from app.models.user import Role


class UserService:

    def __init__(self):
        self.repo = UserRepository()
        self.activity_service = ActivityLogService()

    def get_user(self, user_id, organization_id):
        user = self.repo.find_by_id(user_id, organization_id)
        if not user:
            raise NotFoundError("User not found")
        return self._safe(user)

    def list_users(self, organization_id, pagination):
        users, total = self.repo.list_by_org(
            organization_id, skip=pagination["skip"], limit=pagination["page_size"],
            sort_by=pagination["sort_by"], sort_direction=pagination["sort_direction"],
        )
        return [self._safe(u) for u in users], build_pagination_meta(
            total, pagination["page"], pagination["page_size"]
        )

    def search_users(self, organization_id, pagination):
        users, total = self.repo.search(
            organization_id, pagination["keyword"], skip=pagination["skip"],
            limit=pagination["page_size"], sort_by=pagination["sort_by"],
            sort_direction=pagination["sort_direction"],
        )
        return [self._safe(u) for u in users], build_pagination_meta(
            total, pagination["page"], pagination["page_size"]
        )

    def update_user(self, target_user_id, organization_id, updates, actor_id, actor_role):
        if actor_role not in (Role.SUPER_ADMIN, Role.ADMIN) and str(actor_id) != str(target_user_id):
            raise ForbiddenError("You are not permitted to update this user")

        if "role" in updates and actor_role not in (Role.SUPER_ADMIN, Role.ADMIN):
            raise ForbiddenError("Only admins can change user roles")

        user = self.repo.update(target_user_id, organization_id, updates)
        if not user:
            raise NotFoundError("User not found")

        self.activity_service.log(
            user_id=actor_id, entity_type="user", entity_id=target_user_id,
            action="Updated User", organization_id=organization_id, new_value=updates,
        )
        return self._safe(user)

    def delete_user(self, target_user_id, organization_id, actor_id, actor_role):
        if actor_role not in (Role.SUPER_ADMIN, Role.ADMIN):
            raise ForbiddenError("Only admins can delete users")

        deleted = self.repo.soft_delete(target_user_id, organization_id)
        if not deleted:
            raise NotFoundError("User not found")

        self.activity_service.log(
            user_id=actor_id, entity_type="user", entity_id=target_user_id,
            action="Deleted User", organization_id=organization_id,
        )
        return True

    @staticmethod
    def _safe(user: dict) -> dict:
        safe = serialize_doc(user)
        safe.pop("password_hash", None)
        return safe
