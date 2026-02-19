"""Notification repository for persistence operations."""
from typing import List, Optional
from sqlalchemy import Column, String, DateTime, Boolean, Text
from sqlalchemy.orm import Session

from ..infrastructure.database import Base
from ..domain.notification import Notification
from ..domain.enums import NotificationType


class NotificationModel(Base):
    """SQLAlchemy model for notifications."""
    __tablename__ = "notifications"

    notification_id = Column(String(36), primary_key=True)
    user_id = Column(String(36), nullable=False, index=True)
    notification_type = Column(String(30), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    incident_id = Column(String(36), nullable=True, index=True)
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False)


class NotificationRepository:
    """Repository for notification persistence operations."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, notification: Notification) -> Notification:
        """Persist a new notification."""
        model = NotificationModel(
            notification_id=notification.notification_id,
            user_id=notification.user_id,
            notification_type=notification.notification_type.value,
            title=notification.title,
            message=notification.message,
            incident_id=notification.incident_id,
            is_read=notification.is_read,
            created_at=notification.created_at,
        )
        self.session.add(model)
        self.session.flush()
        return notification

    def get_for_user(
        self, user_id: str, unread_only: bool = False, limit: int = 50
    ) -> List[Notification]:
        """Retrieve notifications for a user, newest first."""
        query = self.session.query(NotificationModel).filter_by(user_id=user_id)
        if unread_only:
            query = query.filter_by(is_read=False)
        models = query.order_by(NotificationModel.created_at.desc()).limit(limit).all()
        return [self._model_to_domain(m) for m in models]

    def count_unread(self, user_id: str) -> int:
        """Count unread notifications for a user."""
        return (
            self.session.query(NotificationModel)
            .filter_by(user_id=user_id, is_read=False)
            .count()
        )

    def mark_read(self, notification_id: str, user_id: str) -> Optional[Notification]:
        """Mark a single notification as read."""
        model = (
            self.session.query(NotificationModel)
            .filter_by(notification_id=notification_id, user_id=user_id)
            .first()
        )
        if not model:
            return None
        model.is_read = True
        self.session.flush()
        return self._model_to_domain(model)

    def mark_all_read(self, user_id: str) -> int:
        """Mark all notifications as read for a user. Returns count updated."""
        count = (
            self.session.query(NotificationModel)
            .filter_by(user_id=user_id, is_read=False)
            .update({"is_read": True})
        )
        self.session.flush()
        return count

    def _model_to_domain(self, model: NotificationModel) -> Notification:
        return Notification(
            notification_id=model.notification_id,
            user_id=model.user_id,
            notification_type=NotificationType(model.notification_type),
            title=model.title,
            message=model.message,
            incident_id=model.incident_id,
            is_read=model.is_read,
            created_at=model.created_at,
        )
