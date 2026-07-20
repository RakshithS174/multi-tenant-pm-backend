"""Business logic for task comments."""
from app.repositories.comment_repo import CommentRepository
from app.repositories.task_repo import TaskRepository
from app.utils.exceptions import NotFoundError, ForbiddenError
from app.utils.serializers import serialize_doc, serialize_list
from app.utils.pagination import build_pagination_meta
from app.services.activity_log_service import ActivityLogService
from app.services.notification_service import NotificationService
from app.models.user import Role


class CommentService:

    def __init__(self):
        self.repo = CommentRepository()
        self.task_repo = TaskRepository()
        self.activity_service = ActivityLogService()
        self.notification_service = NotificationService()

    def add_comment(self, task_id, content, organization_id, actor_id):
        task = self.task_repo.find_by_id(task_id, organization_id)
        if not task:
            raise NotFoundError("Task not found")

        comment = self.repo.create(task_id, actor_id, content, organization_id)

        self.activity_service.log(
            user_id=actor_id, entity_type="comment", entity_id=comment["_id"],
            action="Added Comment", organization_id=organization_id,
            new_value={"task_id": str(task_id)},
        )

        notify_targets = {task.get("assignee"), task.get("reporter")} - {None, str(actor_id)}
        for target in notify_targets:
            self.notification_service.notify_comment_added(target, organization_id, task_id, task["title"])

        return serialize_doc(comment)

    def list_comments(self, task_id, organization_id, pagination):
        comments, total = self.repo.list_by_task(
            task_id, organization_id, skip=pagination["skip"], limit=pagination["page_size"],
        )
        return serialize_list(comments), build_pagination_meta(
            total, pagination["page"], pagination["page_size"]
        )

    def update_comment(self, comment_id, content, organization_id, actor_id, actor_role):
        existing = self.repo.find_by_id(comment_id, organization_id)
        if not existing:
            raise NotFoundError("Comment not found")

        if str(existing["user"]) != str(actor_id) and actor_role not in (Role.SUPER_ADMIN, Role.ADMIN):
            raise ForbiddenError("You can only edit your own comments")

        updated = self.repo.update(comment_id, organization_id, content)
        self.activity_service.log(
            user_id=actor_id, entity_type="comment", entity_id=comment_id,
            action="Updated Comment", organization_id=organization_id,
            old_value={"content": existing["content"]}, new_value={"content": content},
        )
        return serialize_doc(updated)

    def delete_comment(self, comment_id, organization_id, actor_id, actor_role):
        existing = self.repo.find_by_id(comment_id, organization_id)
        if not existing:
            raise NotFoundError("Comment not found")

        if str(existing["user"]) != str(actor_id) and actor_role not in (Role.SUPER_ADMIN, Role.ADMIN):
            raise ForbiddenError("You can only delete your own comments")

        self.repo.soft_delete(comment_id, organization_id)
        self.activity_service.log(
            user_id=actor_id, entity_type="comment", entity_id=comment_id,
            action="Deleted Comment", organization_id=organization_id,
        )
        return True
