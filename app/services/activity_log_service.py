"""Business logic for creating and listing audit/activity logs."""
from app.repositories.activity_log_repo import ActivityLogRepository
from app.utils.serializers import serialize_list
from app.utils.pagination import build_pagination_meta


class ActivityLogService:

    def __init__(self):
        self.repo = ActivityLogRepository()

    def log(self, user_id, entity_type, entity_id, action, organization_id,
            old_value=None, new_value=None):
        """Persist a single audit entry. Never raises to the caller's flow."""
        try:
            self.repo.create(
                user_id=str(user_id), entity_type=entity_type, entity_id=str(entity_id),
                action=action, organization_id=organization_id,
                old_value=old_value, new_value=new_value,
            )
        except Exception:
            # Activity logging must never break the primary business operation.
            pass

    def list_logs(self, organization_id, entity_type=None, entity_id=None, pagination=None):
        pagination = pagination or {"skip": 0, "page_size": 20, "page": 1}
        logs, total = self.repo.list_by_org(
            organization_id, entity_type=entity_type, entity_id=entity_id,
            skip=pagination["skip"], limit=pagination["page_size"],
        )
        return serialize_list(logs), build_pagination_meta(total, pagination["page"], pagination["page_size"])
