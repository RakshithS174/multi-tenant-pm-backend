"""Search endpoints for projects, tasks, and users."""
from flask import g, request
from flask_restx import Namespace, Resource

from app.services.search_service import SearchService
from app.utils.response import success_response
from app.utils.decorators import token_required
from app.utils.pagination import parse_pagination_args

api = Namespace("search", description="Search operations")
search_service = SearchService()


@api.route("/projects")
class SearchProjects(Resource):
    @token_required
    def get(self):
        """Search projects by keyword, status, priority, and date range."""
        pagination = parse_pagination_args()
        projects, meta = search_service.search_projects(
            g.organization_id, pagination,
            status=request.args.get("status"),
            priority=request.args.get("priority"),
            date_from=request.args.get("date_from"),
            date_to=request.args.get("date_to"),
        )
        return success_response("Project search results", projects, 200, meta)


@api.route("/tasks")
class SearchTasks(Resource):
    @token_required
    def get(self):
        """Search tasks by keyword, status, priority, assignee, and date range."""
        pagination = parse_pagination_args()
        tasks, meta = search_service.search_tasks(
            g.organization_id, pagination,
            status=request.args.get("status"),
            priority=request.args.get("priority"),
            assignee=request.args.get("assignee"),
            date_from=request.args.get("date_from"),
            date_to=request.args.get("date_to"),
        )
        return success_response("Task search results", tasks, 200, meta)


@api.route("/users")
class SearchUsers(Resource):
    @token_required
    def get(self):
        """Search users by keyword (name or email)."""
        pagination = parse_pagination_args()
        users, meta = search_service.search_users(g.organization_id, pagination)
        return success_response("User search results", users, 200, meta)
