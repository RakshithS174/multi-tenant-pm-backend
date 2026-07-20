"""Task management endpoints, scoped to the caller's organization."""
from flask import g
from flask_restx import Namespace, Resource

from app.services.task_service import TaskService
from app.utils.response import success_response
from app.utils.decorators import token_required, validate_schema
from app.utils.pagination import parse_pagination_args
from app.utils.validators import TaskCreateSchema, TaskUpdateSchema

api = Namespace("tasks", description="Task management operations")
task_service = TaskService()


@api.route("")
class TaskList(Resource):
    @token_required
    @validate_schema(TaskCreateSchema)
    def post(self, validated_data):
        """Create a new task under a project."""
        task = task_service.create_task(validated_data, g.organization_id, g.user_id)
        return success_response("Task created successfully", task, 201)


@api.route("/project/<string:project_id>")
class TasksByProject(Resource):
    @token_required
    def get(self, project_id):
        """List all tasks belonging to a project (paginated, sortable)."""
        pagination = parse_pagination_args()
        tasks, meta = task_service.list_tasks_by_project(project_id, g.organization_id, pagination)
        return success_response("Tasks fetched successfully", tasks, 200, meta)


@api.route("/<string:task_id>")
class TaskDetail(Resource):
    @token_required
    def get(self, task_id):
        """Get a single task by ID."""
        task = task_service.get_task(task_id, g.organization_id)
        return success_response("Task fetched successfully", task, 200)

    @token_required
    @validate_schema(TaskUpdateSchema)
    def put(self, task_id, validated_data):
        """Update a task's fields, including status and assignee changes."""
        task = task_service.update_task(
            task_id, g.organization_id, validated_data, g.user_id, g.role
        )
        return success_response("Task updated successfully", task, 200)

    @token_required
    def delete(self, task_id):
        """Soft-delete a task."""
        task_service.delete_task(task_id, g.organization_id, g.user_id, g.role)
        return success_response("Task deleted successfully", {}, 200)
