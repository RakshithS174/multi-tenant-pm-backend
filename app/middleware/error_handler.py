"""Global exception handling registered on the Flask application."""
import logging

from marshmallow import ValidationError as MarshmallowValidationError
from werkzeug.exceptions import HTTPException
from flask_limiter.errors import RateLimitExceeded

from app.utils.exceptions import AppError
from app.utils.response import error_response

logger = logging.getLogger("app")


def register_error_handlers(app):
    """Attach handlers so every error in the app returns the standard envelope."""

    @app.errorhandler(AppError)
    def handle_app_error(err):
        logger.warning("AppError: %s", err.message)
        return error_response(err.message, err.status_code, err.errors)

    @app.errorhandler(MarshmallowValidationError)
    def handle_marshmallow_error(err):
        return error_response("Validation failed", 422, err.messages)

    @app.errorhandler(RateLimitExceeded)
    def handle_rate_limit(err):
        return error_response("Too many requests, please slow down", 429)

    @app.errorhandler(404)
    def handle_404(err):
        return error_response("Resource not found", 404)

    @app.errorhandler(405)
    def handle_405(err):
        return error_response("Method not allowed", 405)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err):
        return error_response(err.description or "HTTP error", err.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        logger.exception("Unhandled exception")
        return error_response("Internal server error", 500)


def register_restx_error_handlers(api):
    """Register the same handlers on the Flask-RESTX Api object.

    Flask-RESTX intercepts exceptions raised inside its Resource methods
    before they reach Flask's app-level error handlers, so we mirror the
    handlers here to guarantee the standard response envelope everywhere.
    """

    @api.errorhandler(AppError)
    def handle_app_error(err):
        logger.warning("AppError: %s", err.message)
        body = {"success": False, "message": err.message, "data": {}}
        if err.errors is not None:
            body["errors"] = err.errors
        return body, err.status_code

    @api.errorhandler(MarshmallowValidationError)
    def handle_marshmallow_error(err):
        return {"success": False, "message": "Validation failed", "data": {}, "errors": err.messages}, 422

    @api.errorhandler(RateLimitExceeded)
    def handle_rate_limit(err):
        return {"success": False, "message": "Too many requests, please slow down", "data": {}}, 429

    @api.errorhandler
    def handle_default_error(err):
        logger.exception("Unhandled exception in API namespace")
        return {"success": False, "message": "Internal server error", "data": {}}, 500
