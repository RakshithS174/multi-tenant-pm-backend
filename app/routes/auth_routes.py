"""Authentication endpoints: register org/user, login, refresh, logout."""
from flask import g
from flask_restx import Namespace, Resource

from app.services.auth_service import AuthService
from app.utils.response import success_response
from app.utils.decorators import validate_schema, token_required
from app.utils.validators import (
    RegisterOrganizationSchema, RegisterUserSchema, LoginSchema,
    RefreshTokenSchema, LogoutSchema,
)
from app.extensions import limiter

api = Namespace("auth", description="Authentication operations")
auth_service = AuthService()


@api.route("/register-organization")
class RegisterOrganization(Resource):
    @limiter.limit("10 per hour")
    @validate_schema(RegisterOrganizationSchema)
    def post(self, validated_data):
        """Register a new organization along with its first Super Admin user."""
        result = auth_service.register_organization(validated_data)
        return success_response("Organization registered successfully", result, 201)


@api.route("/register-user")
class RegisterUser(Resource):
    @token_required
    @validate_schema(RegisterUserSchema)
    def post(self, validated_data):
        """Register a new user within the caller's organization (Admin only)."""
        user = auth_service.register_user(validated_data, g.organization_id, g.role)
        return success_response("User registered successfully", user, 201)


@api.route("/login")
class Login(Resource):
    @limiter.limit("20 per hour")
    @validate_schema(LoginSchema)
    def post(self, validated_data):
        """Authenticate a user and issue access/refresh tokens."""
        result = auth_service.login(
            validated_data["email"], validated_data["password"], validated_data["organization_slug"]
        )
        return success_response("Login successful", result, 200)


@api.route("/refresh")
class RefreshToken(Resource):
    @validate_schema(RefreshTokenSchema)
    def post(self, validated_data):
        """Exchange a valid refresh token for a new access/refresh token pair."""
        tokens = auth_service.refresh(validated_data["refresh_token"])
        return success_response("Token refreshed successfully", tokens, 200)


@api.route("/logout")
class Logout(Resource):
    @token_required
    @validate_schema(LogoutSchema)
    def post(self, validated_data):
        """Invalidate the refresh token and blacklist the current access token."""
        auth_service.logout(validated_data["refresh_token"], getattr(g, "jti", None))
        return success_response("Logged out successfully", {}, 200)
