"""Notification service layer."""
from typing import List, Optional
from ..domain.notification import Notification
from ..domain.enums import NotificationType
from ..repositories.notification_repository import NotificationRepository


class NotificationService:
    """Service for notification operations."""

    def __init__(self, repository: NotificationRepository):
        self.repository = repository

    # ---- Creation helpers ----

    def notify_assigned(
        self, user_id: str, engineer_name: str, incident_id: str, incident_title: str
    ) -> Notification:
        """Notify an engineer that they've been assigned to an incident."""
        n = Notification.create(
            user_id=user_id,
            notification_type=NotificationType.ASSIGNED,
            title="You've been assigned",
            message=f"You were assigned to \"{incident_title}\"",
            incident_id=incident_id,
        )
        return self.repository.create(n)

    def notify_status_changed(
        self,
        user_id: str,
        incident_id: str,
        incident_title: str,
        old_status: str,
        new_status: str,
        changed_by: str,
    ) -> Notification:
        """Notify a user that an incident's status changed."""
        n = Notification.create(
            user_id=user_id,
            notification_type=NotificationType.STATUS_CHANGED,
            title="Status updated",
            message=f"\"{incident_title}\" moved from {old_status} → {new_status} by {changed_by}",
            incident_id=incident_id,
        )
        return self.repository.create(n)

    def notify_comment_added(
        self,
        user_id: str,
        incident_id: str,
        incident_title: str,
        commenter: str,
    ) -> Notification:
        """Notify a user that a comment was added to an incident."""
        n = Notification.create(
            user_id=user_id,
            notification_type=NotificationType.COMMENT_ADDED,
            title="New comment",
            message=f"{commenter} commented on \"{incident_title}\"",
            incident_id=incident_id,
        )
        return self.repository.create(n)

    def notify_priority_changed(
        self,
        user_id: str,
        incident_id: str,
        incident_title: str,
        old_priority: str,
        new_priority: str,
        changed_by: str,
    ) -> Notification:
        """Notify a user that an incident's priority changed."""
        n = Notification.create(
            user_id=user_id,
            notification_type=NotificationType.PRIORITY_CHANGED,
            title="Priority changed",
            message=f"\"{incident_title}\" priority changed from {old_priority} → {new_priority} by {changed_by}",
            incident_id=incident_id,
        )
        return self.repository.create(n)

    def notify_reopened(
        self,
        user_id: str,
        incident_id: str,
        incident_title: str,
        reopened_by: str,
    ) -> Notification:
        """Notify a user that an incident was reopened."""
        n = Notification.create(
            user_id=user_id,
            notification_type=NotificationType.REOPENED,
            title="Incident reopened",
            message=f"\"{incident_title}\" was reopened by {reopened_by}",
            incident_id=incident_id,
        )
        return self.repository.create(n)

    # ---- Read helpers ----

    def get_for_user(
        self, user_id: str, unread_only: bool = False, limit: int = 50
    ) -> List[Notification]:
        return self.repository.get_for_user(user_id, unread_only=unread_only, limit=limit)

    def count_unread(self, user_id: str) -> int:
        return self.repository.count_unread(user_id)

    def mark_read(self, notification_id: str, user_id: str) -> Optional[Notification]:
        return self.repository.mark_read(notification_id, user_id)

    def mark_all_read(self, user_id: str) -> int:
        return self.repository.mark_all_read(user_id)
