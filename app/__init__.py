"""Application factory: builds and configures the Flask app instance."""
import logging

from flask import Flask
from flask_cors import CORS
from flask_restx import Api

from app.config import Config
from app.extensions import init_mongo, init_redis
from app.middleware.error_handler import register_error_handlers, register_restx_error_handlers
from app.middleware.rate_limiter import init_rate_limiter
from app.middleware.security_headers import init_security_headers


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    logging.basicConfig(level=logging.INFO)

    # --- Core extensions -------------------------------------------------
    init_mongo(app)
    init_redis(app)
    init_rate_limiter(app)
    init_security_headers(app)

    CORS(app, resources={r"/*": {"origins": app.config["CORS_ORIGINS"]}}, supports_credentials=True)

    # --- Swagger / Flask-RESTX -------------------------------------------
    authorizations = {
        "Bearer": {
            "type": "apiKey",
            "in": "header",
            "name": "Authorization",
            "description": "Type in the *'Value'* input box below: **'Bearer &lt;JWT&gt;'**",
        }
    }
    api = Api(
        app,
        version="1.0",
        title="Multi-Tenant Project Management API",
        description="A multi-tenant SaaS backend for managing organizations, "
                     "projects, tasks, comments, notifications, and more.",
        doc="/api/docs",
        prefix="/api/v1",
        authorizations=authorizations,
        security="Bearer",
    )
    register_restx_error_handlers(api)

    # --- Register namespaces ---------------------------------------------
    from app.routes.auth_routes import api as auth_ns
    from app.routes.organization_routes import api as organization_ns
    from app.routes.user_routes import api as user_ns
    from app.routes.project_routes import api as project_ns
    from app.routes.task_routes import api as task_ns
    from app.routes.comment_routes import api as comment_ns
    from app.routes.notification_routes import api as notification_ns
    from app.routes.dashboard_routes import api as dashboard_ns
    from app.routes.search_routes import api as search_ns
    from app.routes.file_routes import api as file_ns
    from app.routes.activity_log_routes import api as activity_log_ns

    api.add_namespace(auth_ns, path="/auth")
    api.add_namespace(organization_ns, path="/organizations")
    api.add_namespace(user_ns, path="/users")
    api.add_namespace(project_ns, path="/projects")
    api.add_namespace(task_ns, path="/tasks")
    api.add_namespace(comment_ns, path="/comments")
    api.add_namespace(notification_ns, path="/notifications")
    api.add_namespace(dashboard_ns, path="/dashboard")
    api.add_namespace(search_ns, path="/search")
    api.add_namespace(file_ns, path="/files")
    api.add_namespace(activity_log_ns, path="/activity-logs")

    # --- Global exception handling -----------------------------------------
    register_error_handlers(app)

    # --- Health check --------------------------------------------------------
    @app.route("/health")
    def health_check():
        return {"success": True, "message": "Service is healthy", "data": {}}, 200

    # --- MongoDB indexes ---------------------------------------------------
    with app.app_context():
        _ensure_all_indexes()

    return app


def _ensure_all_indexes():
    """Create all MongoDB indexes declared by each repository."""
    from app.repositories.organization_repo import OrganizationRepository
    from app.repositories.user_repo import UserRepository
    from app.repositories.project_repo import ProjectRepository
    from app.repositories.task_repo import TaskRepository
    from app.repositories.comment_repo import CommentRepository
    from app.repositories.activity_log_repo import ActivityLogRepository
    from app.repositories.notification_repo import NotificationRepository
    from app.repositories.attachment_repo import AttachmentRepository

    repos = [
        OrganizationRepository(), UserRepository(), ProjectRepository(),
        TaskRepository(), CommentRepository(), ActivityLogRepository(),
        NotificationRepository(), AttachmentRepository(),
    ]
    for repo in repos:
        try:
            repo.ensure_indexes()
        except Exception as exc:  # pragma: no cover
            logging.getLogger("app").warning("Index creation skipped: %s", exc)
