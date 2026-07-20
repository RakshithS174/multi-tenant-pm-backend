"""Organization management endpoints, scoped to the caller's own tenant."""
from flask import request, g
from flask_restx import Namespace, Resource

from app.services.organization_service import OrganizationService
from app.utils.response import success_response
from app.utils.decorators import token_required, role_required
from app.models.user import Role

api = Namespace("organizations", description="Organization operations")
org_service = OrganizationService()


@api.route("/me")
class CurrentOrganization(Resource):
    @token_required
    def get(self):
        """Get the caller's current organization."""
        org = org_service.get_current(g.organization_id)
        return success_response("Organization fetched successfully", org, 200)

    @token_required
    @role_required(Role.SUPER_ADMIN)
    def put(self):
        """Update the caller's current organization (Super Admin only)."""
        updates = request.get_json(silent=True) or {}
        org = org_service.update_current(g.organization_id, updates, g.user_id)
        return success_response("Organization updated successfully", org, 200)
