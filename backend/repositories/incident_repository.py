"""Incident repository for persistence operations."""
from typing import Optional, List
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, JSON
from sqlalchemy.orm import Session

from ..infrastructure.database import Base
from ..domain.incident import Incident, IncidentEvent
from ..domain.enums import IncidentStatus, IncidentEventType, IncidentPriority


class IncidentModel(Base):
    """SQLAlchemy model for incidents."""
    __tablename__ = 'incidents'
    
    incident_id = Column(String(36), primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(20), nullable=False)
    priority = Column(String(20), nullable=False, default='medium')
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    assigned_engineer = Column(String(255), nullable=True)
    events = Column(JSON, nullable=False, default=list)


class IncidentRepository:
    """Repository for incident persistence operations."""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, incident: Incident) -> Incident:
        """Persist a new incident."""
        model = IncidentModel(
            incident_id=incident.incident_id,
            title=incident.title,
            description=incident.description,
            status=incident.status.value,
            priority=incident.priority.value,
            created_at=incident.created_at,
            updated_at=incident.updated_at,
            assigned_engineer=incident.assigned_engineer,
            events=[event.to_dict() for event in incident.events]
        )
        self.session.add(model)
        self.session.flush()
        return incident
    
    def get_by_id(self, incident_id: str) -> Optional[Incident]:
        """Retrieve an incident by ID."""
        model = self.session.query(IncidentModel).filter_by(incident_id=incident_id).first()
        if not model:
            return None
        return self._model_to_domain(model)
    
    def get_all(self, skip: int = 0, limit: int = 100) -> List[Incident]:
        """Retrieve all incidents with pagination."""
        models = self.session.query(IncidentModel).order_by(
            IncidentModel.created_at.desc()
        ).offset(skip).limit(limit).all()
        return [self._model_to_domain(model) for model in models]
    
    def update(self, incident: Incident) -> Incident:
        """Update an existing incident."""
        model = self.session.query(IncidentModel).filter_by(
            incident_id=incident.incident_id
        ).first()
        
        if not model:
            raise ValueError(f"Incident {incident.incident_id} not found")
        
        model.title = incident.title
        model.description = incident.description
        model.status = incident.status.value
        model.priority = incident.priority.value
        model.updated_at = incident.updated_at
        model.assigned_engineer = incident.assigned_engineer
        model.events = [event.to_dict() for event in incident.events]
        
        self.session.flush()
        return incident
    
    def _model_to_domain(self, model: IncidentModel) -> Incident:
        """Convert SQLAlchemy model to domain entity."""
        events = []
        for event_dict in (model.events or []):
            event = IncidentEvent(
                event_id=event_dict['event_id'],
                incident_id=event_dict['incident_id'],
                event_type=IncidentEventType(event_dict['event_type']),
                timestamp=datetime.fromisoformat(event_dict['timestamp']),
                old_status=IncidentStatus(event_dict['old_status']) if event_dict.get('old_status') else None,
                new_status=IncidentStatus(event_dict['new_status']) if event_dict.get('new_status') else None,
                assigned_engineer=event_dict.get('assigned_engineer'),
                metadata=event_dict.get('metadata', {})
            )
            events.append(event)
        
        return Incident(
            incident_id=model.incident_id,
            title=model.title,
            description=model.description,
            status=IncidentStatus(model.status),
            priority=IncidentPriority(model.priority) if model.priority else IncidentPriority.MEDIUM,
            created_at=model.created_at,
            updated_at=model.updated_at,
            assigned_engineer=model.assigned_engineer,
            events=events
        )

