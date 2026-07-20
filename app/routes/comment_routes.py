"""Task comment endpoints."""
from flask import g
from flask_restx import Namespace, Resource

from app.services.comment_service import CommentService
from app.utils.response import success_response
from app.utils.decorators import token_required, validate_schema
from app.utils.pagination import parse_pagination_args
from app.utils.validators import CommentCreateSchema, CommentUpdateSchema

api = Namespace("comments", description="Task comment operations")
comment_service = CommentService()


@api.route("/task/<string:task_id>")
class CommentsByTask(Resource):
    @token_required
    def get(self, task_id):
        """List all comments on a task (paginated, oldest first)."""
        pagination = parse_pagination_args()
        comments, meta = comment_service.list_comments(task_id, g.organization_id, pagination)
        return success_response("Comments fetched successfully", comments, 200, meta)

    @token_required
    @validate_schema(CommentCreateSchema)
    def post(self, task_id, validated_data):
        """Add a comment to a task."""
        comment = comment_service.add_comment(
            task_id, validated_data["content"], g.organization_id, g.user_id
        )
        return success_response("Comment added successfully", comment, 201)


@api.route("/<string:comment_id>")
class CommentDetail(Resource):
    @token_required
    @validate_schema(CommentUpdateSchema)
    def put(self, comment_id, validated_data):
        """Edit an existing comment (author or admin only)."""
        comment = comment_service.update_comment(
            comment_id, validated_data["content"], g.organization_id, g.user_id, g.role
        )
        return success_response("Comment updated successfully", comment, 200)

    @token_required
    def delete(self, comment_id):
        """Delete a comment (author or admin only)."""
        comment_service.delete_comment(comment_id, g.organization_id, g.user_id, g.role)
        return success_response("Comment deleted successfully", {}, 200)
