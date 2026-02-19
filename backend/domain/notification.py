"""Notification domain entity."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from uuid import uuid4

from .enums import NotificationType


@dataclass
class Notification:
    """In-app notification for a user."""
    notification_id: str
    user_id: str
    notification_type: NotificationType
    title: str
    message: str
    incident_id: Optional[str]
    is_read: bool
    created_at: datetime

    @classmethod
    def create(
        cls,
        user_id: str,
        notification_type: NotificationType,
        title: str,
        message: str,
        incident_id: Optional[str] = None,
    ) -> "Notification":
        """Create a new notification."""
        return cls(
            notification_id=str(uuid4()),
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            message=message,
            incident_id=incident_id,
            is_read=False,
            created_at=datetime.utcnow(),
        )

    def mark_read(self) -> None:
        self.is_read = True

    def to_dict(self) -> dict:
        return {
            "notification_id": self.notification_id,
            "user_id": self.user_id,
            "notification_type": self.notification_type.value,
            "title": self.title,
            "message": self.message,
            "incident_id": self.incident_id,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat(),
        }
