"""File attachment endpoints for projects and tasks."""
from flask import g, request, send_file
from flask_restx import Namespace, Resource

from app.services.file_service import FileService
from app.repositories.attachment_repo import AttachmentRepository
from app.utils.response import success_response
from app.utils.decorators import token_required
from app.utils.pagination import parse_pagination_args
from app.utils.exceptions import ValidationError, NotFoundError

api = Namespace("files", description="File upload/attachment operations")
file_service = FileService()
attachment_repo = AttachmentRepository()


@api.route("/upload/<string:entity_type>/<string:entity_id>")
class UploadFile(Resource):
    @token_required
    def post(self, entity_type, entity_id):
        """Upload a file attachment. entity_type: PROJECT_DOCUMENT or TASK_ATTACHMENT."""
        if "file" not in request.files:
            raise ValidationError("No file part in the request")
        file_storage = request.files["file"]
        attachment = file_service.upload(
            entity_type.upper(), entity_id, file_storage, g.organization_id, g.user_id
        )
        return success_response("File uploaded successfully", attachment, 201)


@api.route("/entity/<string:entity_type>/<string:entity_id>")
class ListFilesForEntity(Resource):
    @token_required
    def get(self, entity_type, entity_id):
        """List attachments belonging to a project or task."""
        pagination = parse_pagination_args()
        attachments, meta = file_service.list_for_entity(
            entity_type.upper(), entity_id, g.organization_id, pagination
        )
        return success_response("Attachments fetched successfully", attachments, 200, meta)


@api.route("/<string:attachment_id>/download")
class DownloadFile(Resource):
    @token_required
    def get(self, attachment_id):
        """Download a previously uploaded attachment."""
        attachment = attachment_repo.find_by_id(attachment_id, g.organization_id)
        if not attachment:
            raise NotFoundError("Attachment not found")
        return send_file(
            attachment["path"],
            as_attachment=True,
            download_name=attachment["original_name"],
        )


@api.route("/<string:attachment_id>")
class DeleteFile(Resource):
    @token_required
    def delete(self, attachment_id):
        """Delete an attachment."""
        file_service.delete(attachment_id, g.organization_id, g.user_id)
        return success_response("Attachment deleted successfully", {}, 200)
