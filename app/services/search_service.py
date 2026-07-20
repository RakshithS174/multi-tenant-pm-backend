"""Business logic for cross-entity search (projects, tasks, users)."""
from dateutil import parser as date_parser

from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.user_service import UserService
from app.utils.exceptions import ValidationError


def _parse_date(value):
    if not value:
        return None
    try:
        return date_parser.parse(value)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid date format: {value}")


class SearchService:

    def __init__(self):
        self.project_service = ProjectService()
        self.task_service = TaskService()
        self.user_service = UserService()

    def search_projects(self, organization_id, pagination, status=None, priority=None,
                         date_from=None, date_to=None):
        return self.project_service.search_projects(
            organization_id, pagination, status=status, priority=priority,
            date_from=_parse_date(date_from), date_to=_parse_date(date_to),
        )

    def search_tasks(self, organization_id, pagination, status=None, priority=None,
                      assignee=None, date_from=None, date_to=None):
        return self.task_service.search_tasks(
            organization_id, pagination, status=status, priority=priority, assignee=assignee,
            date_from=_parse_date(date_from), date_to=_parse_date(date_to),
        )

    def search_users(self, organization_id, pagination):
        return self.user_service.search_users(organization_id, pagination)
