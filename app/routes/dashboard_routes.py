"""Dashboard analytics endpoints."""
from flask import g
from flask_restx import Namespace, Resource

from app.services.dashboard_service import DashboardService
from app.utils.response import success_response
from app.utils.decorators import token_required

api = Namespace("dashboard", description="Dashboard analytics operations")
dashboard_service = DashboardService()


@api.route("/summary")
class DashboardSummary(Resource):
    @token_required
    def get(self):
        """Get aggregated dashboard metrics for the caller's organization.

        Includes total projects, total/completed/pending/overdue tasks,
        tasks per user, project progress by status, and average completion time.
        """
        summary = dashboard_service.get_summary(g.organization_id)
        return success_response("Dashboard summary fetched successfully", summary, 200)
