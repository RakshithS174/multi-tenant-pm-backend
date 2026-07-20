"""Activity/audit log endpoints."""
from flask import g, request
from flask_restx import Namespace, Resource

from app.services.activity_log_service import ActivityLogService
from app.utils.response import success_response
from app.utils.decorators import token_required
from app.utils.pagination import parse_pagination_args

api = Namespace("activity-logs", description="Audit trail operations")
activity_log_service = ActivityLogService()


@api.route("")
class ActivityLogList(Resource):
    @token_required
    def get(self):
        """List audit log entries for the organization. Supports ?entity_type=&entity_id=."""
        pagination = parse_pagination_args()
        logs, meta = activity_log_service.list_logs(
            g.organization_id,
            entity_type=request.args.get("entity_type"),
            entity_id=request.args.get("entity_id"),
            pagination=pagination,
        )
        return success_response("Activity logs fetched successfully", logs, 200, meta)
