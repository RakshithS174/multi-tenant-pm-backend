"""Business logic for uploading and managing file attachments."""
from app.repositories.attachment_repo import AttachmentRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.task_repo import TaskRepository
from app.utils.file_storage import save_file, delete_file
from app.utils.exceptions import NotFoundError, ValidationError
from app.utils.serializers import serialize_doc, serialize_list
from app.utils.pagination import build_pagination_meta
from app.services.activity_log_service import ActivityLogService
from app.models.attachment import AttachmentType


class FileService:

    def __init__(self):
        self.repo = AttachmentRepository()
        self.project_repo = ProjectRepository()
        self.task_repo = TaskRepository()
        self.activity_service = ActivityLogService()

    def upload(self, entity_type, entity_id, file_storage, organization_id, actor_id):
        if entity_type == AttachmentType.PROJECT_DOCUMENT:
            entity = self.project_repo.find_by_id(entity_id, organization_id)
        elif entity_type == AttachmentType.TASK_ATTACHMENT:
            entity = self.task_repo.find_by_id(entity_id, organization_id)
        else:
            raise ValidationError("Invalid entity_type; must be PROJECT_DOCUMENT or TASK_ATTACHMENT")

        if not entity:
            raise NotFoundError("Target entity not found in this organization")

        file_meta = save_file(file_storage, str(organization_id))
        attachment = self.repo.create(entity_type, entity_id, file_meta, actor_id, organization_id)

        self.activity_service.log(
            user_id=actor_id, entity_type="attachment", entity_id=attachment["_id"],
            action="Uploaded Attachment", organization_id=organization_id,
            new_value={"original_name": file_meta["original_name"]},
        )
        return serialize_doc(attachment)

    def list_for_entity(self, entity_type, entity_id, organization_id, pagination):
        attachments, total = self.repo.list_by_entity(
            entity_type, entity_id, organization_id,
            skip=pagination["skip"], limit=pagination["page_size"],
        )
        return serialize_list(attachments), build_pagination_meta(
            total, pagination["page"], pagination["page_size"]
        )

    def delete(self, attachment_id, organization_id, actor_id):
        attachment = self.repo.find_by_id(attachment_id, organization_id)
        if not attachment:
            raise NotFoundError("Attachment not found")

        delete_file(attachment["path"])
        self.repo.soft_delete(attachment_id, organization_id)

        self.activity_service.log(
            user_id=actor_id, entity_type="attachment", entity_id=attachment_id,
            action="Deleted Attachment", organization_id=organization_id,
        )
        return True
