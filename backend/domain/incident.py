"""Incident domain entity with business rules and invariants."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from .enums import IncidentStatus, IncidentEventType, IncidentPriority
from .errors import InvalidStateTransitionError, MissingRequiredFieldError, InvalidOperationError


@dataclass
class IncidentEvent:
    """Immutable event representing a state change."""
    event_id: str
    incident_id: str
    event_type: IncidentEventType
    timestamp: datetime
    old_status: Optional[IncidentStatus]
    new_status: Optional[IncidentStatus]
    assigned_engineer: Optional[str]
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert event to dictionary."""
        return {
            'event_id': self.event_id,
            'incident_id': self.incident_id,
            'event_type': self.event_type.value,
            'timestamp': self.timestamp.isoformat(),
            'old_status': self.old_status.value if self.old_status else None,
            'new_status': self.new_status.value if self.new_status else None,
            'assigned_engineer': self.assigned_engineer,
            'metadata': self.metadata
        }


@dataclass
class Incident:
    """Incident domain entity with business rules."""
    incident_id: str
    title: str
    description: str
    status: IncidentStatus
    priority: IncidentPriority
    created_at: datetime
    updated_at: datetime
    assigned_engineer: Optional[str] = None
    events: List[IncidentEvent] = field(default_factory=list)

    @classmethod
    def create(cls, title: str, description: str, priority: IncidentPriority = IncidentPriority.MEDIUM) -> 'Incident':
        """Create a new incident."""
        now = datetime.utcnow()
        incident_id = str(uuid4())
        
        incident = cls(
            incident_id=incident_id,
            title=title,
            description=description,
            status=IncidentStatus.OPEN,
            priority=priority,
            created_at=now,
            updated_at=now
        )
        
        # Generate creation event
        event = IncidentEvent(
            event_id=str(uuid4()),
            incident_id=incident_id,
            event_type=IncidentEventType.CREATED,
            timestamp=now,
            old_status=None,
            new_status=IncidentStatus.OPEN,
            assigned_engineer=None
        )
        incident.events.append(event)
        
        return incident

    def assign(self, engineer: str) -> IncidentEvent:
        """Assign an engineer to the incident."""
        if not engineer:
            raise MissingRequiredFieldError("Engineer name is required for assignment")
        
        self.assigned_engineer = engineer
        self.updated_at = datetime.utcnow()
        
        event = IncidentEvent(
            event_id=str(uuid4()),
            incident_id=self.incident_id,
            event_type=IncidentEventType.ASSIGNED,
            timestamp=self.updated_at,
            old_status=self.status,
            new_status=self.status,
            assigned_engineer=engineer
        )
        self.events.append(event)
        return event

    def move_to_in_progress(self) -> IncidentEvent:
        """Move incident to IN_PROGRESS status."""
        if self.status != IncidentStatus.OPEN:
            raise InvalidStateTransitionError(
                f"Cannot move to IN_PROGRESS from {self.status.value}. "
                f"Current status must be OPEN."
            )
        
        if not self.assigned_engineer:
            raise MissingRequiredFieldError(
                "Cannot move to IN_PROGRESS without an assigned engineer"
            )
        
        old_status = self.status
        self.status = IncidentStatus.IN_PROGRESS
        self.updated_at = datetime.utcnow()
        
        event = IncidentEvent(
            event_id=str(uuid4()),
            incident_id=self.incident_id,
            event_type=IncidentEventType.STATUS_CHANGED,
            timestamp=self.updated_at,
            old_status=old_status,
            new_status=self.status,
            assigned_engineer=self.assigned_engineer
        )
        self.events.append(event)
        return event

    def resolve(self) -> IncidentEvent:
        """Resolve the incident."""
        if self.status != IncidentStatus.IN_PROGRESS:
            raise InvalidStateTransitionError(
                f"Cannot resolve incident from {self.status.value}. "
                f"Current status must be IN_PROGRESS."
            )
        
        if not self.assigned_engineer:
            raise MissingRequiredFieldError(
                "Cannot resolve incident without an assigned engineer"
            )
        
        old_status = self.status
        self.status = IncidentStatus.RESOLVED
        self.updated_at = datetime.utcnow()
        
        event = IncidentEvent(
            event_id=str(uuid4()),
            incident_id=self.incident_id,
            event_type=IncidentEventType.STATUS_CHANGED,
            timestamp=self.updated_at,
            old_status=old_status,
            new_status=self.status,
            assigned_engineer=self.assigned_engineer
        )
        self.events.append(event)
        return event

    def close(self) -> IncidentEvent:
        """Close the incident."""
        if self.status != IncidentStatus.RESOLVED:
            raise InvalidStateTransitionError(
                f"Cannot close incident from {self.status.value}. "
                f"Current status must be RESOLVED."
            )
        
        old_status = self.status
        self.status = IncidentStatus.CLOSED
        self.updated_at = datetime.utcnow()
        
        event = IncidentEvent(
            event_id=str(uuid4()),
            incident_id=self.incident_id,
            event_type=IncidentEventType.STATUS_CHANGED,
            timestamp=self.updated_at,
            old_status=old_status,
            new_status=self.status,
            assigned_engineer=self.assigned_engineer
        )
        self.events.append(event)
        return event

    def reopen(self, is_admin: bool = False) -> IncidentEvent:
        """Reopen a closed incident (admin only)."""
        if self.status != IncidentStatus.CLOSED:
            raise InvalidStateTransitionError(
                f"Cannot reopen incident from {self.status.value}. "
                f"Current status must be CLOSED."
            )
        
        if not is_admin:
            raise InvalidOperationError(
                "Only administrators can reopen closed incidents"
            )
        
        old_status = self.status
        self.status = IncidentStatus.OPEN
        self.updated_at = datetime.utcnow()
        
        event = IncidentEvent(
            event_id=str(uuid4()),
            incident_id=self.incident_id,
            event_type=IncidentEventType.REOPENED,
            timestamp=self.updated_at,
            old_status=old_status,
            new_status=self.status,
            assigned_engineer=self.assigned_engineer,
            metadata={'reopened_by_admin': True}
        )
        self.events.append(event)
        return event

    def get_valid_transitions(self) -> List[str]:
        """Get list of valid transition method names for current state."""
        transitions = []
        
        if self.status == IncidentStatus.OPEN:
            if self.assigned_engineer:
                transitions.append('move_to_in_progress')
        
        if self.status == IncidentStatus.IN_PROGRESS:
            transitions.append('resolve')
        
        if self.status == IncidentStatus.RESOLVED:
            transitions.append('close')
        
        return transitions

    def change_priority(self, new_priority: IncidentPriority) -> IncidentEvent:
        """Change the priority of the incident."""
        if self.status == IncidentStatus.CLOSED:
            raise InvalidOperationError("Cannot change priority of a closed incident")

        old_priority = self.priority
        self.priority = new_priority
        self.updated_at = datetime.utcnow()

        event = IncidentEvent(
            event_id=str(uuid4()),
            incident_id=self.incident_id,
            event_type=IncidentEventType.PRIORITY_CHANGED,
            timestamp=self.updated_at,
            old_status=self.status,
            new_status=self.status,
            assigned_engineer=self.assigned_engineer,
            metadata={'old_priority': old_priority.value, 'new_priority': new_priority.value},
        )
        self.events.append(event)
        return event

    def to_dict(self) -> dict:
        """Convert incident to dictionary."""
        return {
            'incident_id': self.incident_id,
            'title': self.title,
            'description': self.description,
            'status': self.status.value,
            'priority': self.priority.value,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'assigned_engineer': self.assigned_engineer,
            'valid_transitions': self.get_valid_transitions(),
            'event_count': len(self.events)
        }

