"""Business logic for notifications."""
from app.repositories.notification_repo import NotificationRepository
from app.utils.exceptions import NotFoundError
from app.utils.serializers import serialize_list
from app.utils.pagination import build_pagination_meta
from app.models.notification import NotificationType


class NotificationService:

    def __init__(self):
        self.repo = NotificationRepository()

    def notify(self, user_id, organization_id, notif_type, message, entity_type, entity_id):
        """Create a notification. Never raises to the caller's flow."""
        if not user_id:
            return
        try:
            self.repo.create(
                user_id=str(user_id), organization_id=organization_id, notif_type=notif_type,
                message=message, entity_type=entity_type, entity_id=str(entity_id),
            )
        except Exception:
            pass

    def notify_task_assigned(self, assignee_id, organization_id, task):
        self.notify(
            assignee_id, organization_id, NotificationType.TASK_ASSIGNED,
            f"You have been assigned to task '{task['title']}'", "task", task["_id"],
        )

    def notify_status_changed(self, user_id, organization_id, entity_type, entity_name, new_status):
        self.notify(
            user_id, organization_id, NotificationType.STATUS_CHANGED,
            f"Status of '{entity_name}' changed to '{new_status}'", entity_type, entity_name,
        )

    def notify_comment_added(self, user_id, organization_id, task_id, task_title):
        self.notify(
            user_id, organization_id, NotificationType.COMMENT_ADDED,
            f"New comment added on task '{task_title}'", "task", task_id,
        )

    def list_for_user(self, user_id, organization_id, is_read=None, pagination=None):
        pagination = pagination or {"skip": 0, "page_size": 20, "page": 1}
        notifications, total = self.repo.list_by_user(
            user_id, organization_id, is_read=is_read,
            skip=pagination["skip"], limit=pagination["page_size"],
        )
        return serialize_list(notifications), build_pagination_meta(total, pagination["page"], pagination["page_size"])

    def mark_read(self, notification_id, user_id, organization_id):
        updated = self.repo.mark_read(notification_id, user_id, organization_id)
        if not updated:
            raise NotFoundError("Notification not found")
        return True

    def mark_all_read(self, user_id, organization_id):
        return self.repo.mark_all_read(user_id, organization_id)

    def unread_count(self, user_id, organization_id):
        return self.repo.unread_count(user_id, organization_id)
