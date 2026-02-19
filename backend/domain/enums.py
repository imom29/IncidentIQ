"""Domain enumerations."""
from enum import Enum


class IncidentStatus(str, Enum):
    """Incident status enumeration."""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class IncidentPriority(str, Enum):
    """Incident priority / severity enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class UserRole(str, Enum):
    """User role enumeration."""
    ADMIN = "admin"
    ENGINEER = "engineer"
    VIEWER = "viewer"


class IncidentEventType(str, Enum):
    """Incident event type enumeration."""
    CREATED = "created"
    ASSIGNED = "assigned"
    STATUS_CHANGED = "status_changed"
    REOPENED = "reopened"
    PRIORITY_CHANGED = "priority_changed"
    COMMENT_ADDED = "comment_added"


class NotificationType(str, Enum):
    """Notification type enumeration."""
    ASSIGNED = "assigned"
    STATUS_CHANGED = "status_changed"
    COMMENT_ADDED = "comment_added"
    PRIORITY_CHANGED = "priority_changed"
    REOPENED = "reopened"

