"""Business logic for organization management (Super Admin scope)."""
from app.repositories.organization_repo import OrganizationRepository
from app.utils.exceptions import NotFoundError
from app.utils.serializers import serialize_doc
from app.services.activity_log_service import ActivityLogService


class OrganizationService:

    def __init__(self):
        self.repo = OrganizationRepository()
        self.activity_service = ActivityLogService()

    def get_current(self, organization_id):
        org = self.repo.find_by_id(organization_id)
        if not org:
            raise NotFoundError("Organization not found")
        return serialize_doc(org)

    def update_current(self, organization_id, updates, actor_id):
        allowed = {k: v for k, v in updates.items() if k in ("name", "is_active")}
        org = self.repo.update(organization_id, allowed)
        if not org:
            raise NotFoundError("Organization not found")
        self.activity_service.log(
            user_id=actor_id, entity_type="organization", entity_id=organization_id,
            action="Updated Organization", organization_id=organization_id, new_value=allowed,
        )
        return serialize_doc(org)
