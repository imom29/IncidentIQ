"""Integration tests for API endpoints."""
import pytest
import json

from backend.repositories.incident_repository import IncidentRepository
from backend.services.incident_service import IncidentService


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check(self, client):
        """Test health check returns 200."""
        response = client.get('/api/v1/health')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'healthy'


class TestCreateIncident:
    """Test incident creation endpoint."""
    
    def test_create_incident_success(self, client):
        """Test successful incident creation."""
        response = client.post(
            '/api/v1/incidents',
            json={'title': 'Test Incident', 'description': 'Test Description'},
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['title'] == 'Test Incident'
        assert data['description'] == 'Test Description'
        assert data['status'] == 'open'
        assert 'incident_id' in data
        assert 'request_id' not in data  # Should not be in success response
    
    def test_create_incident_missing_fields(self, client):
        """Test creating incident with missing fields."""
        response = client.post(
            '/api/v1/incidents',
            json={'title': 'Test'},
            content_type='application/json'
        )
        
        assert response.status_code == 500  # Pydantic validation error


class TestListIncidents:
    """Test incident listing endpoint."""
    
    def test_list_incidents_empty(self, client):
        """Test listing incidents when none exist."""
        response = client.get('/api/v1/incidents')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, list)
        assert len(data) == 0
    
    def test_list_incidents_with_data(self, client, db_session):
        """Test listing incidents with data."""
        # Create an incident via service
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        service.create_incident("Test 1", "Description 1")
        service.create_incident("Test 2", "Description 2")
        db_session.commit()
        
        response = client.get('/api/v1/incidents')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data) == 2
        assert data[0]['title'] == 'Test 2'  # Most recent first


class TestGetIncident:
    """Test get incident endpoint."""
    
    def test_get_incident_success(self, client, db_session):
        """Test successful incident retrieval."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        db_session.commit()
        
        response = client.get(f'/api/v1/incidents/{incident.incident_id}')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['incident_id'] == incident.incident_id
        assert data['title'] == 'Test'
    
    def test_get_incident_not_found(self, client):
        """Test getting non-existent incident."""
        response = client.get('/api/v1/incidents/non-existent-id')
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data
        assert 'request_id' in data


class TestAssignEngineer:
    """Test engineer assignment endpoint."""
    
    def test_assign_engineer_success(self, client, db_session):
        """Test successful engineer assignment."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        db_session.commit()
        
        response = client.post(
            f'/api/v1/incidents/{incident.incident_id}/assign',
            json={'engineer': 'John Doe'},
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['assigned_engineer'] == 'John Doe'
    
    def test_assign_engineer_not_found(self, client):
        """Test assigning to non-existent incident."""
        response = client.post(
            '/api/v1/incidents/non-existent/assign',
            json={'engineer': 'John Doe'},
            content_type='application/json'
        )
        
        assert response.status_code == 404


class TestStateTransitions:
    """Test state transition endpoints."""
    
    def test_move_to_in_progress_success(self, client, db_session):
        """Test successful move to IN_PROGRESS."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        service.assign_engineer(incident.incident_id, "John Doe")
        db_session.commit()
        
        response = client.post(
            f'/api/v1/incidents/{incident.incident_id}/transition/move_to_in_progress',
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'in_progress'
    
    def test_move_to_in_progress_without_assignment_fails(self, client, db_session):
        """Test that moving to IN_PROGRESS without assignment fails."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        db_session.commit()
        
        response = client.post(
            f'/api/v1/incidents/{incident.incident_id}/transition/move_to_in_progress',
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'request_id' in data
    
    def test_resolve_success(self, client, db_session):
        """Test successful resolution."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        service.assign_engineer(incident.incident_id, "John Doe")
        service.move_to_in_progress(incident.incident_id)
        db_session.commit()
        
        response = client.post(
            f'/api/v1/incidents/{incident.incident_id}/transition/resolve',
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'resolved'
    
    def test_close_success(self, client, db_session):
        """Test successful closure."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        service.assign_engineer(incident.incident_id, "John Doe")
        service.move_to_in_progress(incident.incident_id)
        service.resolve_incident(incident.incident_id)
        db_session.commit()
        
        response = client.post(
            f'/api/v1/incidents/{incident.incident_id}/transition/close',
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'closed'
    
    def test_invalid_transition_returns_error(self, client, db_session):
        """Test that invalid transition returns error."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        db_session.commit()
        
        # Try to resolve from OPEN (invalid)
        response = client.post(
            f'/api/v1/incidents/{incident.incident_id}/transition/resolve',
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data


class TestReopenIncident:
    """Test reopen endpoint."""
    
    def test_reopen_as_admin_success(self, client, db_session):
        """Test successful reopen as admin."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        service.assign_engineer(incident.incident_id, "John Doe")
        service.move_to_in_progress(incident.incident_id)
        service.resolve_incident(incident.incident_id)
        service.close_incident(incident.incident_id)
        db_session.commit()
        
        response = client.post(
            f'/api/v1/incidents/{incident.incident_id}/reopen',
            headers={'X-Admin': 'true'},
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'open'
    
    def test_reopen_without_admin_fails(self, client, db_session):
        """Test that reopening without admin header fails."""
        repository = IncidentRepository(db_session)
        service = IncidentService(repository)
        incident = service.create_incident("Test", "Description")
        service.assign_engineer(incident.incident_id, "John Doe")
        service.move_to_in_progress(incident.incident_id)
        service.resolve_incident(incident.incident_id)
        service.close_incident(incident.incident_id)
        db_session.commit()
        
        response = client.post(
            f'/api/v1/incidents/{incident.incident_id}/reopen',
            content_type='application/json'
        )
        
        assert response.status_code == 403
        data = json.loads(response.data)
        assert 'error' in data


class TestErrorHandling:
    """Test error handling."""
    
    def test_error_response_includes_request_id(self, client):
        """Test that error responses include request_id."""
        response = client.get('/api/v1/incidents/non-existent')
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'request_id' in data
        assert 'error' in data
        assert 'message' in data

