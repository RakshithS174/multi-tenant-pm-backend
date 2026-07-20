"""Attachment document schema (MongoDB collection: attachments)."""
from datetime import datetime, timezone


class AttachmentType:
    PROJECT_DOCUMENT = "PROJECT_DOCUMENT"
    TASK_ATTACHMENT = "TASK_ATTACHMENT"


class Attachment:
    COLLECTION = "attachments"

    @staticmethod
    def new(entity_type: str, entity_id, file_meta: dict, uploaded_by, organization_id) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "entity_type": entity_type,
            "entity_id": entity_id,
            "original_name": file_meta["original_name"],
            "stored_name": file_meta["stored_name"],
            "path": file_meta["path"],
            "size_bytes": file_meta["size_bytes"],
            "content_type": file_meta["content_type"],
            "uploaded_by": uploaded_by,
            "organization_id": organization_id,
            "created_at": now,
            "deleted_at": None,
            "is_deleted": False,
        }
