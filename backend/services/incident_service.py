"""Incident service layer - orchestrates domain and repository."""
from typing import Optional, List
from sqlalchemy.orm import Session

from ..domain.incident import Incident
from ..domain.enums import IncidentPriority
from ..domain.errors import DomainError
from ..repositories.incident_repository import IncidentRepository


class IncidentService:
    """Service for incident operations."""
    
    def __init__(self, repository: IncidentRepository):
        self.repository = repository
    
    def create_incident(self, title: str, description: str, priority: IncidentPriority = IncidentPriority.MEDIUM) -> Incident:
        """Create a new incident."""
        incident = Incident.create(title, description, priority)
        return self.repository.create(incident)
    
    def get_incident(self, incident_id: str) -> Optional[Incident]:
        """Get an incident by ID."""
        return self.repository.get_by_id(incident_id)
    
    def list_incidents(self, skip: int = 0, limit: int = 100) -> List[Incident]:
        """List all incidents."""
        return self.repository.get_all(skip=skip, limit=limit)
    
    def change_priority(self, incident_id: str, priority: IncidentPriority) -> Incident:
        """Change the priority of an incident."""
        incident = self.repository.get_by_id(incident_id)
        if not incident:
            raise ValueError(f"Incident {incident_id} not found")
        
        incident.change_priority(priority)
        return self.repository.update(incident)
    
    def assign_engineer(self, incident_id: str, engineer: str) -> Incident:
        """Assign an engineer to an incident."""
        incident = self.repository.get_by_id(incident_id)
        if not incident:
            raise ValueError(f"Incident {incident_id} not found")
        
        incident.assign(engineer)
        return self.repository.update(incident)
    
    def move_to_in_progress(self, incident_id: str) -> Incident:
        """Move incident to IN_PROGRESS status."""
        incident = self.repository.get_by_id(incident_id)
        if not incident:
            raise ValueError(f"Incident {incident_id} not found")
        
        incident.move_to_in_progress()
        return self.repository.update(incident)
    
    def resolve_incident(self, incident_id: str) -> Incident:
        """Resolve an incident."""
        incident = self.repository.get_by_id(incident_id)
        if not incident:
            raise ValueError(f"Incident {incident_id} not found")
        
        incident.resolve()
        return self.repository.update(incident)
    
    def close_incident(self, incident_id: str) -> Incident:
        """Close an incident."""
        incident = self.repository.get_by_id(incident_id)
        if not incident:
            raise ValueError(f"Incident {incident_id} not found")
        
        incident.close()
        return self.repository.update(incident)
    
    def reopen_incident(self, incident_id: str, is_admin: bool = False) -> Incident:
        """Reopen a closed incident (admin only)."""
        incident = self.repository.get_by_id(incident_id)
        if not incident:
            raise ValueError(f"Incident {incident_id} not found")
        
        incident.reopen(is_admin=is_admin)
        return self.repository.update(incident)

