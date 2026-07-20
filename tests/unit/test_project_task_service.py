"""Unit tests for project and task service business logic."""
import pytest

from app.services.auth_service import AuthService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.utils.exceptions import ForbiddenError, NotFoundError


@pytest.fixture()
def context(app):
    with app.app_context():
        auth_service = AuthService()
        org_result = auth_service.register_organization({
            "organization_name": "Acme Corp", "organization_slug": "acme",
            "admin_name": "Alice", "admin_email": "alice@acme.com",
            "admin_password": "SuperSecret123",
        })
        org_id = org_result["organization"]["id"]
        admin_id = org_result["user"]["id"]

        employee = auth_service.register_user(
            {"name": "Eve", "email": "eve@acme.com", "password": "SuperSecret123", "role": "employee"},
            org_id, "super_admin",
        )
        yield {
            "org_id": org_id, "admin_id": admin_id, "employee_id": employee["id"],
        }


def test_create_and_get_project(app, context):
    with app.app_context():
        service = ProjectService()
        project = service.create_project(
            {"name": "Website Revamp", "description": "Redo the site", "status": "Planning",
             "priority": "High", "assigned_members": [context["employee_id"]]},
            context["org_id"], context["admin_id"],
        )
        fetched = service.get_project(project["id"], context["org_id"])
        assert fetched["name"] == "Website Revamp"


def test_employee_cannot_delete_project(app, context):
    with app.app_context():
        service = ProjectService()
        project = service.create_project(
            {"name": "Website Revamp", "status": "Planning", "priority": "High"},
            context["org_id"], context["admin_id"],
        )
        with pytest.raises(ForbiddenError):
            service.delete_project(project["id"], context["org_id"], context["employee_id"], "employee")


def test_create_task_requires_valid_project(app, context):
    with app.app_context():
        task_service = TaskService()
        from app.utils.exceptions import ValidationError
        with pytest.raises(ValidationError):
            task_service.create_task(
                {"project_id": "000000000000000000000000", "title": "Do something"},
                context["org_id"], context["admin_id"],
            )


def test_employee_can_only_update_own_assigned_task(app, context):
    with app.app_context():
        project_service = ProjectService()
        task_service = TaskService()

        project = project_service.create_project(
            {"name": "Website Revamp", "status": "Planning", "priority": "High"},
            context["org_id"], context["admin_id"],
        )
        task = task_service.create_task(
            {"project_id": project["id"], "title": "Build homepage", "assignee": context["employee_id"]},
            context["org_id"], context["admin_id"],
        )

        updated = task_service.update_task(
            task["id"], context["org_id"], {"status": "In Progress"},
            context["employee_id"], "employee",
        )
        assert updated["status"] == "In Progress"

        other_task = task_service.create_task(
            {"project_id": project["id"], "title": "Design logo"},
            context["org_id"], context["admin_id"],
        )
        with pytest.raises(ForbiddenError):
            task_service.update_task(
                other_task["id"], context["org_id"], {"status": "Done"},
                context["employee_id"], "employee",
            )


def test_task_not_found_raises(app, context):
    with app.app_context():
        task_service = TaskService()
        with pytest.raises(NotFoundError):
            task_service.get_task("000000000000000000000000", context["org_id"])
