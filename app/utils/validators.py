"""Marshmallow schemas used to validate incoming request payloads."""
from marshmallow import Schema, fields, validate, EXCLUDE

ROLES = ["super_admin", "admin", "manager", "employee"]
PROJECT_STATUSES = ["Planning", "Active", "On Hold", "Completed"]
PROJECT_PRIORITIES = ["Low", "Medium", "High", "Critical"]
TASK_STATUSES = ["Todo", "In Progress", "Review", "Done"]
TASK_PRIORITIES = ["Low", "Medium", "High", "Critical"]


class BaseSchema(Schema):
    class Meta:
        unknown = EXCLUDE


class RegisterOrganizationSchema(BaseSchema):
    organization_name = fields.String(required=True, validate=validate.Length(min=2, max=120))
    organization_slug = fields.String(required=False, validate=validate.Length(min=2, max=60))
    admin_name = fields.String(required=True, validate=validate.Length(min=2, max=120))
    admin_email = fields.Email(required=True)
    admin_password = fields.String(required=True, validate=validate.Length(min=8, max=128))


class RegisterUserSchema(BaseSchema):
    name = fields.String(required=True, validate=validate.Length(min=2, max=120))
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))
    role = fields.String(required=True, validate=validate.OneOf(ROLES))


class LoginSchema(BaseSchema):
    email = fields.Email(required=True)
    password = fields.String(required=True)
    organization_slug = fields.String(required=True)


class RefreshTokenSchema(BaseSchema):
    refresh_token = fields.String(required=True)


class LogoutSchema(BaseSchema):
    refresh_token = fields.String(required=True)


class ProjectCreateSchema(BaseSchema):
    name = fields.String(required=True, validate=validate.Length(min=2, max=200))
    description = fields.String(required=False, allow_none=True, load_default="")
    status = fields.String(required=False, validate=validate.OneOf(PROJECT_STATUSES), load_default="Planning")
    deadline = fields.DateTime(required=False, allow_none=True)
    priority = fields.String(required=False, validate=validate.OneOf(PROJECT_PRIORITIES), load_default="Medium")
    assigned_members = fields.List(fields.String(), required=False, load_default=list)


class ProjectUpdateSchema(BaseSchema):
    name = fields.String(required=False, validate=validate.Length(min=2, max=200))
    description = fields.String(required=False, allow_none=True)
    status = fields.String(required=False, validate=validate.OneOf(PROJECT_STATUSES))
    deadline = fields.DateTime(required=False, allow_none=True)
    priority = fields.String(required=False, validate=validate.OneOf(PROJECT_PRIORITIES))
    assigned_members = fields.List(fields.String(), required=False)


class TaskCreateSchema(BaseSchema):
    project_id = fields.String(required=True)
    title = fields.String(required=True, validate=validate.Length(min=2, max=200))
    description = fields.String(required=False, allow_none=True, load_default="")
    due_date = fields.DateTime(required=False, allow_none=True)
    status = fields.String(required=False, validate=validate.OneOf(TASK_STATUSES), load_default="Todo")
    assignee = fields.String(required=False, allow_none=True)
    priority = fields.String(required=False, validate=validate.OneOf(TASK_PRIORITIES), load_default="Medium")
    estimated_hours = fields.Float(required=False, load_default=0.0)
    actual_hours = fields.Float(required=False, load_default=0.0)


class TaskUpdateSchema(BaseSchema):
    title = fields.String(required=False, validate=validate.Length(min=2, max=200))
    description = fields.String(required=False, allow_none=True)
    due_date = fields.DateTime(required=False, allow_none=True)
    status = fields.String(required=False, validate=validate.OneOf(TASK_STATUSES))
    assignee = fields.String(required=False, allow_none=True)
    priority = fields.String(required=False, validate=validate.OneOf(TASK_PRIORITIES))
    estimated_hours = fields.Float(required=False)
    actual_hours = fields.Float(required=False)


class CommentCreateSchema(BaseSchema):
    content = fields.String(required=True, validate=validate.Length(min=1, max=5000))


class CommentUpdateSchema(BaseSchema):
    content = fields.String(required=True, validate=validate.Length(min=1, max=5000))


class UserUpdateSchema(BaseSchema):
    name = fields.String(required=False, validate=validate.Length(min=2, max=120))
    role = fields.String(required=False, validate=validate.OneOf(ROLES))
    is_active = fields.Boolean(required=False)


class PaginationQuerySchema(BaseSchema):
    page = fields.Integer(required=False, load_default=1, validate=validate.Range(min=1))
    page_size = fields.Integer(required=False, load_default=20, validate=validate.Range(min=1, max=100))
    sort_by = fields.String(required=False, load_default="created_at")
    sort_order = fields.String(required=False, load_default="desc", validate=validate.OneOf(["asc", "desc"]))
