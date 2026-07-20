"""Project management endpoints, scoped to the caller's organization."""
from flask import g
from flask_restx import Namespace, Resource

from app.services.project_service import ProjectService
from app.utils.response import success_response
from app.utils.decorators import token_required, role_required, validate_schema, cache_response
from app.utils.pagination import parse_pagination_args
from app.utils.validators import ProjectCreateSchema, ProjectUpdateSchema
from app.models.user import Role

api = Namespace("projects", description="Project management operations")
project_service = ProjectService()


@api.route("")
class ProjectList(Resource):
    @token_required
    @cache_response(ttl_seconds=30, key_prefix="cache")
    def get(self):
        """List all projects in the caller's organization (paginated, sortable)."""
        pagination = parse_pagination_args()
        projects, meta = project_service.list_projects(g.organization_id, pagination)
        return success_response("Projects fetched successfully", projects, 200, meta)

    @token_required
    @role_required(Role.SUPER_ADMIN, Role.ADMIN, Role.MANAGER)
    @validate_schema(ProjectCreateSchema)
    def post(self, validated_data):
        """Create a new project (Admin/Manager only)."""
        project = project_service.create_project(validated_data, g.organization_id, g.user_id)
        return success_response("Project created successfully", project, 201)


@api.route("/<string:project_id>")
class ProjectDetail(Resource):
    @token_required
    def get(self, project_id):
        """Get a single project by ID."""
        project = project_service.get_project(project_id, g.organization_id)
        return success_response("Project fetched successfully", project, 200)

    @token_required
    @role_required(Role.SUPER_ADMIN, Role.ADMIN, Role.MANAGER)
    @validate_schema(ProjectUpdateSchema)
    def put(self, project_id, validated_data):
        """Update a project's fields, including status transitions."""
        project = project_service.update_project(
            project_id, g.organization_id, validated_data, g.user_id, g.role
        )
        return success_response("Project updated successfully", project, 200)

    @token_required
    @role_required(Role.SUPER_ADMIN, Role.ADMIN, Role.MANAGER)
    def delete(self, project_id):
        """Soft-delete a project."""
        project_service.delete_project(project_id, g.organization_id, g.user_id, g.role)
        return success_response("Project deleted successfully", {}, 200)
