"""User management endpoints, scoped to the caller's organization."""
from flask import g
from flask_restx import Namespace, Resource

from app.services.user_service import UserService
from app.utils.response import success_response
from app.utils.decorators import token_required, role_required, validate_schema
from app.utils.pagination import parse_pagination_args
from app.utils.validators import UserUpdateSchema
from app.models.user import Role

api = Namespace("users", description="User management operations")
user_service = UserService()


@api.route("")
class UserList(Resource):
    @token_required
    def get(self):
        """List all users in the caller's organization (paginated, sortable)."""
        pagination = parse_pagination_args()
        users, meta = user_service.list_users(g.organization_id, pagination)
        return success_response("Users fetched successfully", users, 200, meta)


@api.route("/<string:user_id>")
class UserDetail(Resource):
    @token_required
    def get(self, user_id):
        """Get a single user by ID within the caller's organization."""
        user = user_service.get_user(user_id, g.organization_id)
        return success_response("User fetched successfully", user, 200)

    @token_required
    @validate_schema(UserUpdateSchema)
    def put(self, user_id, validated_data):
        """Update a user's profile, role, or active status."""
        user = user_service.update_user(
            user_id, g.organization_id, validated_data, g.user_id, g.role
        )
        return success_response("User updated successfully", user, 200)

    @token_required
    @role_required(Role.SUPER_ADMIN, Role.ADMIN)
    def delete(self, user_id):
        """Soft-delete a user (Admin only)."""
        user_service.delete_user(user_id, g.organization_id, g.user_id, g.role)
        return success_response("User deleted successfully", {}, 200)
