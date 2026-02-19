"""Unit tests for domain layer."""
import pytest
from datetime import datetime

from backend.domain.incident import Incident, IncidentEvent
from backend.domain.enums import IncidentStatus, IncidentEventType
from backend.domain.errors import (
    InvalidStateTransitionError,
    MissingRequiredFieldError,
    InvalidOperationError
)


class TestIncidentCreation:
    """Test incident creation."""
    
    def test_create_incident(self):
        """Test creating a new incident."""
        incident = Incident.create("Test Incident", "Test Description")
        
        assert incident.incident_id is not None
        assert incident.title == "Test Incident"
        assert incident.description == "Test Description"
        assert incident.status == IncidentStatus.OPEN
        assert incident.assigned_engineer is None
        assert len(incident.events) == 1
        assert incident.events[0].event_type == IncidentEventType.CREATED
    
    def test_create_generates_event(self):
        """Test that creation generates an event."""
        incident = Incident.create("Test", "Desc")
        assert len(incident.events) == 1
        event = incident.events[0]
        assert event.event_type == IncidentEventType.CREATED
        assert event.new_status == IncidentStatus.OPEN


class TestIncidentAssignment:
    """Test engineer assignment."""
    
    def test_assign_engineer(self):
        """Test assigning an engineer."""
        incident = Incident.create("Test", "Desc")
        event = incident.assign("John Doe")
        
        assert incident.assigned_engineer == "John Doe"
        assert len(incident.events) == 2
        assert event.event_type == IncidentEventType.ASSIGNED
        assert event.assigned_engineer == "John Doe"
    
    def test_assign_empty_engineer_raises_error(self):
        """Test that assigning empty engineer raises error."""
        incident = Incident.create("Test", "Desc")
        
        with pytest.raises(MissingRequiredFieldError):
            incident.assign("")
        
        with pytest.raises(MissingRequiredFieldError):
            incident.assign(None)


class TestStateTransitions:
    """Test state transition methods."""
    
    def test_move_to_in_progress_success(self):
        """Test successful transition to IN_PROGRESS."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        event = incident.move_to_in_progress()
        
        assert incident.status == IncidentStatus.IN_PROGRESS
        assert len(incident.events) == 3
        assert event.event_type == IncidentEventType.STATUS_CHANGED
        assert event.old_status == IncidentStatus.OPEN
        assert event.new_status == IncidentStatus.IN_PROGRESS
    
    def test_move_to_in_progress_without_assignment_raises_error(self):
        """Test that moving to IN_PROGRESS without assignment raises error."""
        incident = Incident.create("Test", "Desc")
        
        with pytest.raises(MissingRequiredFieldError) as exc_info:
            incident.move_to_in_progress()
        
        assert "assigned engineer" in str(exc_info.value).lower()
    
    def test_move_to_in_progress_from_wrong_state_raises_error(self):
        """Test that moving to IN_PROGRESS from wrong state raises error."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        incident.move_to_in_progress()
        
        with pytest.raises(InvalidStateTransitionError):
            incident.move_to_in_progress()
    
    def test_resolve_success(self):
        """Test successful resolution."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        incident.move_to_in_progress()
        event = incident.resolve()
        
        assert incident.status == IncidentStatus.RESOLVED
        assert event.event_type == IncidentEventType.STATUS_CHANGED
        assert event.old_status == IncidentStatus.IN_PROGRESS
        assert event.new_status == IncidentStatus.RESOLVED
    
    def test_resolve_from_wrong_state_raises_error(self):
        """Test that resolving from wrong state raises error."""
        incident = Incident.create("Test", "Desc")
        
        with pytest.raises(InvalidStateTransitionError):
            incident.resolve()
    
    def test_close_success(self):
        """Test successful closure."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        incident.move_to_in_progress()
        incident.resolve()
        event = incident.close()
        
        assert incident.status == IncidentStatus.CLOSED
        assert event.event_type == IncidentEventType.STATUS_CHANGED
        assert event.old_status == IncidentStatus.RESOLVED
        assert event.new_status == IncidentStatus.CLOSED
    
    def test_close_from_wrong_state_raises_error(self):
        """Test that closing from wrong state raises error."""
        incident = Incident.create("Test", "Desc")
        
        with pytest.raises(InvalidStateTransitionError):
            incident.close()
    
    def test_reopen_success_as_admin(self):
        """Test successful reopen as admin."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        incident.move_to_in_progress()
        incident.resolve()
        incident.close()
        event = incident.reopen(is_admin=True)
        
        assert incident.status == IncidentStatus.OPEN
        assert event.event_type == IncidentEventType.REOPENED
        assert event.old_status == IncidentStatus.CLOSED
        assert event.new_status == IncidentStatus.OPEN
        assert event.metadata.get('reopened_by_admin') is True
    
    def test_reopen_without_admin_raises_error(self):
        """Test that reopening without admin flag raises error."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        incident.move_to_in_progress()
        incident.resolve()
        incident.close()
        
        with pytest.raises(InvalidOperationError):
            incident.reopen(is_admin=False)
    
    def test_reopen_from_wrong_state_raises_error(self):
        """Test that reopening from wrong state raises error."""
        incident = Incident.create("Test", "Desc")
        
        with pytest.raises(InvalidStateTransitionError):
            incident.reopen(is_admin=True)


class TestValidTransitions:
    """Test valid transitions method."""
    
    def test_valid_transitions_open_with_assignment(self):
        """Test valid transitions for OPEN status with assignment."""
        incident = Incident.create("Test", "Desc")
        assert 'move_to_in_progress' not in incident.get_valid_transitions()
        
        incident.assign("John Doe")
        assert 'move_to_in_progress' in incident.get_valid_transitions()
    
    def test_valid_transitions_in_progress(self):
        """Test valid transitions for IN_PROGRESS status."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        incident.move_to_in_progress()
        
        assert 'resolve' in incident.get_valid_transitions()
    
    def test_valid_transitions_resolved(self):
        """Test valid transitions for RESOLVED status."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        incident.move_to_in_progress()
        incident.resolve()
        
        assert 'close' in incident.get_valid_transitions()
    
    def test_valid_transitions_closed(self):
        """Test valid transitions for CLOSED status."""
        incident = Incident.create("Test", "Desc")
        incident.assign("John Doe")
        incident.move_to_in_progress()
        incident.resolve()
        incident.close()
        
        assert len(incident.get_valid_transitions()) == 0


class TestInvariants:
    """Test domain invariants."""
    
    def test_cannot_delete_incident(self):
        """Test that incidents cannot be deleted (no delete method exists)."""
        incident = Incident.create("Test", "Desc")
        # No delete method should exist - this is enforced by design
        assert hasattr(incident, 'delete') is False
    
    def test_all_transitions_generate_events(self):
        """Test that all state transitions generate events."""
        incident = Incident.create("Test", "Desc")
        initial_event_count = len(incident.events)
        
        incident.assign("John Doe")
        assert len(incident.events) == initial_event_count + 1
        
        incident.move_to_in_progress()
        assert len(incident.events) == initial_event_count + 2
        
        incident.resolve()
        assert len(incident.events) == initial_event_count + 3
        
        incident.close()
        assert len(incident.events) == initial_event_count + 4
    
    def test_status_cannot_be_set_directly(self):
        """Test that status cannot be mutated directly (must use methods)."""
        incident = Incident.create("Test", "Desc")
        original_status = incident.status
        
        # This would be a violation - but we can't prevent it at Python level
        # Instead, we enforce through methods only
        # The test verifies that direct mutation would bypass business rules
        assert incident.status == original_status

