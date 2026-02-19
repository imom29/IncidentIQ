"""Notification API route handlers."""
from flask import Blueprint, request, jsonify, g
from pydantic import BaseModel
from typing import Optional, List

from ..services.notification_service import NotificationService
from ..repositories.notification_repository import NotificationRepository
from ..infrastructure.auth import auth_required
from ..infrastructure.request_context import get_request_id
from ..api.schemas import ErrorResponseSchema

notification_bp = Blueprint("notifications", __name__, url_prefix="/api/v1/notifications")


def _get_notification_service() -> NotificationService:
    session = g.db_session
    repository = NotificationRepository(session)
    return NotificationService(repository)


def _commit():
    try:
        g.db_session.commit()
    except Exception:
        g.db_session.rollback()
        raise


# ---- Response schemas ----

class NotificationResponseSchema(BaseModel):
    notification_id: str
    user_id: str
    notification_type: str
    title: str
    message: str
    incident_id: Optional[str]
    is_read: bool
    created_at: str


# ---- Endpoints ----

@notification_bp.route("", methods=["GET"])
@auth_required
def list_notifications():
    """Get notifications for the current user."""
    request_id = get_request_id()
    try:
        unread_only = request.args.get("unread_only", "false").lower() == "true"
        limit = int(request.args.get("limit", 50))
        service = _get_notification_service()
        notifications = service.get_for_user(
            g.current_user_id, unread_only=unread_only, limit=limit
        )
        unread_count = service.count_unread(g.current_user_id)

        return jsonify({
            "notifications": [
                NotificationResponseSchema(**n.to_dict()).dict()
                for n in notifications
            ],
            "unread_count": unread_count,
        }), 200
    except Exception as e:
        resp = ErrorResponseSchema(error="InternalError", message=str(e), request_id=request_id)
        return jsonify(resp.dict()), 500


@notification_bp.route("/unread-count", methods=["GET"])
@auth_required
def unread_count():
    """Get just the unread notification count (lightweight poll endpoint)."""
    request_id = get_request_id()
    try:
        service = _get_notification_service()
        count = service.count_unread(g.current_user_id)
        return jsonify({"unread_count": count}), 200
    except Exception as e:
        resp = ErrorResponseSchema(error="InternalError", message=str(e), request_id=request_id)
        return jsonify(resp.dict()), 500


@notification_bp.route("/<notification_id>/read", methods=["PATCH"])
@auth_required
def mark_read(notification_id: str):
    """Mark a single notification as read."""
    request_id = get_request_id()
    try:
        service = _get_notification_service()
        notification = service.mark_read(notification_id, g.current_user_id)
        _commit()
        if not notification:
            resp = ErrorResponseSchema(
                error="NotFoundError",
                message="Notification not found",
                request_id=request_id,
            )
            return jsonify(resp.dict()), 404

        return jsonify(NotificationResponseSchema(**notification.to_dict()).dict()), 200
    except Exception as e:
        resp = ErrorResponseSchema(error="InternalError", message=str(e), request_id=request_id)
        return jsonify(resp.dict()), 500


@notification_bp.route("/read-all", methods=["PATCH"])
@auth_required
def mark_all_read():
    """Mark all notifications as read for the current user."""
    request_id = get_request_id()
    try:
        service = _get_notification_service()
        count = service.mark_all_read(g.current_user_id)
        _commit()
        return jsonify({"marked_read": count}), 200
    except Exception as e:
        resp = ErrorResponseSchema(error="InternalError", message=str(e), request_id=request_id)
        return jsonify(resp.dict()), 500
