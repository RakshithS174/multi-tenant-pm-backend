"""Notification endpoints for the authenticated user."""
from flask import g, request
from flask_restx import Namespace, Resource

from app.services.notification_service import NotificationService
from app.utils.response import success_response
from app.utils.decorators import token_required
from app.utils.pagination import parse_pagination_args

api = Namespace("notifications", description="Notification operations")
notification_service = NotificationService()


@api.route("")
class NotificationList(Resource):
    @token_required
    def get(self):
        """List notifications for the current user. Supports ?is_read=true/false."""
        pagination = parse_pagination_args()
        is_read_param = request.args.get("is_read")
        is_read = None
        if is_read_param is not None:
            is_read = is_read_param.lower() == "true"
        notifications, meta = notification_service.list_for_user(
            g.user_id, g.organization_id, is_read=is_read, pagination=pagination
        )
        return success_response("Notifications fetched successfully", notifications, 200, meta)


@api.route("/<string:notification_id>/read")
class MarkNotificationRead(Resource):
    @token_required
    def put(self, notification_id):
        """Mark a single notification as read."""
        notification_service.mark_read(notification_id, g.user_id, g.organization_id)
        return success_response("Notification marked as read", {}, 200)


@api.route("/read-all")
class MarkAllNotificationsRead(Resource):
    @token_required
    def put(self):
        """Mark all notifications for the current user as read."""
        count = notification_service.mark_all_read(g.user_id, g.organization_id)
        return success_response("All notifications marked as read", {"updated_count": count}, 200)


@api.route("/unread-count")
class UnreadCount(Resource):
    @token_required
    def get(self):
        """Get the count of unread notifications for the current user."""
        count = notification_service.unread_count(g.user_id, g.organization_id)
        return success_response("Unread count fetched successfully", {"unread_count": count}, 200)
