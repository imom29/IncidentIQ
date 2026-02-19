"""API route handlers."""
import random
from flask import Blueprint, request, jsonify, g
from sqlalchemy.orm import Session

from ..services.incident_service import IncidentService
from ..services.comment_service import CommentService
from ..services.notification_service import NotificationService
from ..repositories.incident_repository import IncidentRepository
from ..repositories.comment_repository import CommentRepository
from ..repositories.user_repository import UserRepository
from ..repositories.notification_repository import NotificationRepository
from ..domain.enums import UserRole, IncidentPriority
from ..domain.errors import DomainError, InvalidStateTransitionError, MissingRequiredFieldError, InvalidOperationError
from ..infrastructure.request_context import get_request_id
from ..infrastructure.auth import auth_required, role_required
from .schemas import (
    IncidentCreateSchema,
    IncidentAssignSchema,
    IncidentResponseSchema,
    IncidentEventResponseSchema,
    PriorityChangeSchema,
    CommentCreateSchema,
    CommentResponseSchema,
    ErrorResponseSchema
)

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')


def get_service() -> IncidentService:
    """Get incident service instance."""
    session: Session = g.db_session
    repository = IncidentRepository(session)
    return IncidentService(repository)


def get_user_repository() -> UserRepository:
    """Get user repository instance."""
    session: Session = g.db_session
    return UserRepository(session)


def get_comment_service() -> CommentService:
    """Get comment service instance."""
    session: Session = g.db_session
    repository = CommentRepository(session)
    return CommentService(repository)


def get_notification_service() -> NotificationService:
    """Get notification service instance."""
    session: Session = g.db_session
    repository = NotificationRepository(session)
    return NotificationService(repository)


def _resolve_engineer_user_id(display_name: str):
    """Resolve an engineer display name to a user_id, returns None if not found."""
    if not display_name:
        return None
    user_repo = get_user_repository()
    user = user_repo.get_by_display_name(display_name)
    return user.user_id if user else None


def commit_session():
    """Commit the current database session."""
    try:
        g.db_session.commit()
    except Exception:
        g.db_session.rollback()
        raise


def handle_domain_error(error: DomainError, request_id: str) -> tuple:
    """Convert domain error to HTTP response."""
    if isinstance(error, InvalidStateTransitionError):
        status_code = 400
    elif isinstance(error, MissingRequiredFieldError):
        status_code = 400
    elif isinstance(error, InvalidOperationError):
        status_code = 403
    else:
        status_code = 400
    
    response = ErrorResponseSchema(
        error=error.__class__.__name__,
        message=str(error),
        request_id=request_id
    )
    return jsonify(response.dict()), status_code


@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'}), 200


@api_bp.route('/engineers', methods=['GET'])
@auth_required
def list_engineers():
    """List all users with the engineer role."""
    request_id = get_request_id()
    try:
        user_repo = get_user_repository()
        engineers = user_repo.get_by_role(UserRole.ENGINEER)
        return jsonify([
            {
                'user_id': eng.user_id,
                'username': eng.username,
                'display_name': eng.display_name or eng.username,
            }
            for eng in engineers
        ]), 200
    except Exception as e:
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


@api_bp.route('/incidents', methods=['POST'])
@role_required(UserRole.ADMIN, UserRole.ENGINEER)
def create_incident():
    """Create a new incident."""
    request_id = get_request_id()
    
    try:
        schema = IncidentCreateSchema(**request.json)
        service = get_service()
        incident = service.create_incident(
            schema.title,
            schema.description,
            IncidentPriority(schema.priority),
        )

        # Auto-assign a random engineer
        user_repo = get_user_repository()
        engineers = user_repo.get_by_role(UserRole.ENGINEER)
        if engineers:
            chosen = random.choice(engineers)
            engineer_name = chosen.display_name or chosen.username
            incident.assign(engineer_name)
            service.repository.update(incident)

            # Notify assigned engineer
            try:
                ns = get_notification_service()
                ns.notify_assigned(
                    user_id=chosen.user_id,
                    engineer_name=engineer_name,
                    incident_id=incident.incident_id,
                    incident_title=incident.title,
                )
            except Exception:
                pass  # Don't fail incident creation if notification fails

        commit_session()
        
        return jsonify(IncidentResponseSchema(**incident.to_dict()).dict()), 201
    except Exception as e:
        if isinstance(e, DomainError):
            return handle_domain_error(e, request_id)
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


@api_bp.route('/incidents', methods=['GET'])
@auth_required
def list_incidents():
    """List all incidents."""
    request_id = get_request_id()
    
    try:
        skip = int(request.args.get('skip', 0))
        limit = int(request.args.get('limit', 100))
        
        service = get_service()
        incidents = service.list_incidents(skip=skip, limit=limit)
        
        return jsonify([
            IncidentResponseSchema(**incident.to_dict()).dict()
            for incident in incidents
        ]), 200
    except Exception as e:
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


# ---- Priority Endpoints ----


@api_bp.route('/incidents/<incident_id>/priority', methods=['PUT'])
@role_required(UserRole.ADMIN, UserRole.ENGINEER)
def change_priority(incident_id: str):
    """Change an incident's priority."""
    request_id = get_request_id()

    try:
        schema = PriorityChangeSchema(**request.json)
        service = get_service()
        old_incident = service.get_incident(incident_id)
        old_priority = old_incident.priority.value if old_incident else 'unknown'
        incident = service.change_priority(incident_id, IncidentPriority(schema.priority))
        commit_session()

        # Notify assigned engineer about priority change
        try:
            engineer_uid = _resolve_engineer_user_id(incident.assigned_engineer)
            if engineer_uid and engineer_uid != g.current_user_id:
                ns = get_notification_service()
                ns.notify_priority_changed(
                    user_id=engineer_uid,
                    incident_id=incident.incident_id,
                    incident_title=incident.title,
                    old_priority=old_priority,
                    new_priority=incident.priority.value,
                    changed_by=g.current_username,
                )
                g.db_session.commit()
        except Exception:
            pass

        return jsonify(IncidentResponseSchema(**incident.to_dict()).dict()), 200
    except ValueError as e:
        response = ErrorResponseSchema(
            error='NotFoundError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 404
    except Exception as e:
        if isinstance(e, DomainError):
            return handle_domain_error(e, request_id)
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


# ---- Comment Endpoints ----


@api_bp.route('/incidents/<incident_id>/comments', methods=['GET'])
@auth_required
def get_comments(incident_id: str):
    """Get all comments for an incident."""
    request_id = get_request_id()

    try:
        comment_service = get_comment_service()
        comments = comment_service.get_comments(incident_id)
        return jsonify([CommentResponseSchema(**c.to_dict()).dict() for c in comments]), 200
    except Exception as e:
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


@api_bp.route('/incidents/<incident_id>/comments', methods=['POST'])
@auth_required
def add_comment(incident_id: str):
    """Add a comment to an incident."""
    request_id = get_request_id()

    try:
        # Verify incident exists
        service = get_service()
        incident = service.get_incident(incident_id)
        if not incident:
            response = ErrorResponseSchema(
                error='NotFoundError',
                message=f"Incident {incident_id} not found",
                request_id=request_id
            )
            return jsonify(response.dict()), 404

        schema = CommentCreateSchema(**request.json)
        comment_service = get_comment_service()
        comment = comment_service.add_comment(
            incident_id=incident_id,
            author_id=g.current_user_id,
            author_name=g.current_username,
            content=schema.content,
        )
        commit_session()

        # Notify assigned engineer about the new comment
        try:
            engineer_uid = _resolve_engineer_user_id(incident.assigned_engineer)
            if engineer_uid and engineer_uid != g.current_user_id:
                ns = get_notification_service()
                ns.notify_comment_added(
                    user_id=engineer_uid,
                    incident_id=incident_id,
                    incident_title=incident.title,
                    commenter=g.current_username,
                )
                g.db_session.commit()
        except Exception:
            pass

        return jsonify(CommentResponseSchema(**comment.to_dict()).dict()), 201
    except Exception as e:
        if isinstance(e, DomainError):
            return handle_domain_error(e, request_id)
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


@api_bp.route('/incidents/<incident_id>', methods=['GET'])
@auth_required
def get_incident(incident_id: str):
    """Get a specific incident."""
    request_id = get_request_id()
    
    try:
        service = get_service()
        incident = service.get_incident(incident_id)
        
        if not incident:
            response = ErrorResponseSchema(
                error='NotFoundError',
                message=f"Incident {incident_id} not found",
                request_id=request_id
            )
            return jsonify(response.dict()), 404
        
        return jsonify(IncidentResponseSchema(**incident.to_dict()).dict()), 200
    except Exception as e:
        if isinstance(e, DomainError):
            return handle_domain_error(e, request_id)
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


@api_bp.route('/incidents/<incident_id>/assign', methods=['POST'])
@role_required(UserRole.ADMIN, UserRole.ENGINEER)
def assign_engineer(incident_id: str):
    """Assign an engineer to an incident."""
    request_id = get_request_id()
    
    try:
        schema = IncidentAssignSchema(**request.json)
        service = get_service()
        incident = service.assign_engineer(incident_id, schema.engineer)
        commit_session()

        # Notify the newly assigned engineer
        try:
            engineer_uid = _resolve_engineer_user_id(schema.engineer)
            if engineer_uid and engineer_uid != g.current_user_id:
                ns = get_notification_service()
                ns.notify_assigned(
                    user_id=engineer_uid,
                    engineer_name=schema.engineer,
                    incident_id=incident.incident_id,
                    incident_title=incident.title,
                )
                g.db_session.commit()
        except Exception:
            pass

        return jsonify(IncidentResponseSchema(**incident.to_dict()).dict()), 200
    except ValueError as e:
        response = ErrorResponseSchema(
            error='NotFoundError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 404
    except Exception as e:
        if isinstance(e, DomainError):
            return handle_domain_error(e, request_id)
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


@api_bp.route('/incidents/<incident_id>/transition/<transition>', methods=['POST'])
@role_required(UserRole.ADMIN, UserRole.ENGINEER)
def transition_incident(incident_id: str, transition: str):
    """Handle incident state transitions."""
    request_id = get_request_id()
    
    try:
        service = get_service()
        old_incident = service.get_incident(incident_id)
        old_status = old_incident.status.value if old_incident else 'unknown'

        if transition == 'move_to_in_progress':
            incident = service.move_to_in_progress(incident_id)
        elif transition == 'resolve':
            incident = service.resolve_incident(incident_id)
        elif transition == 'close':
            incident = service.close_incident(incident_id)
        else:
            response = ErrorResponseSchema(
                error='InvalidTransitionError',
                message=f"Unknown transition: {transition}",
                request_id=request_id
            )
            return jsonify(response.dict()), 400
        
        commit_session()

        # Notify assigned engineer about the status change
        try:
            engineer_uid = _resolve_engineer_user_id(incident.assigned_engineer)
            if engineer_uid and engineer_uid != g.current_user_id:
                ns = get_notification_service()
                ns.notify_status_changed(
                    user_id=engineer_uid,
                    incident_id=incident.incident_id,
                    incident_title=incident.title,
                    old_status=old_status,
                    new_status=incident.status.value,
                    changed_by=g.current_username,
                )
                g.db_session.commit()
        except Exception:
            pass

        return jsonify(IncidentResponseSchema(**incident.to_dict()).dict()), 200
    except ValueError as e:
        response = ErrorResponseSchema(
            error='NotFoundError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 404
    except Exception as e:
        if isinstance(e, DomainError):
            return handle_domain_error(e, request_id)
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


@api_bp.route('/incidents/<incident_id>/reopen', methods=['POST'])
@role_required(UserRole.ADMIN)
def reopen_incident(incident_id: str):
    """Reopen a closed incident (admin only)."""
    request_id = get_request_id()
    
    try:
        service = get_service()
        incident = service.reopen_incident(incident_id, is_admin=True)
        commit_session()

        # Notify assigned engineer about the reopen
        try:
            engineer_uid = _resolve_engineer_user_id(incident.assigned_engineer)
            if engineer_uid and engineer_uid != g.current_user_id:
                ns = get_notification_service()
                ns.notify_reopened(
                    user_id=engineer_uid,
                    incident_id=incident.incident_id,
                    incident_title=incident.title,
                    reopened_by=g.current_username,
                )
                g.db_session.commit()
        except Exception:
            pass

        return jsonify(IncidentResponseSchema(**incident.to_dict()).dict()), 200
    except ValueError as e:
        response = ErrorResponseSchema(
            error='NotFoundError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 404
    except Exception as e:
        if isinstance(e, DomainError):
            return handle_domain_error(e, request_id)
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500


@api_bp.route('/incidents/<incident_id>/events', methods=['GET'])
@auth_required
def get_incident_events(incident_id: str):
    """Get events for an incident."""
    request_id = get_request_id()
    
    try:
        service = get_service()
        incident = service.get_incident(incident_id)
        
        if not incident:
            response = ErrorResponseSchema(
                error='NotFoundError',
                message=f"Incident {incident_id} not found",
                request_id=request_id
            )
            return jsonify(response.dict()), 404
        
        return jsonify([
            IncidentEventResponseSchema(**event.to_dict()).dict()
            for event in incident.events
        ]), 200
    except Exception as e:
        response = ErrorResponseSchema(
            error='InternalError',
            message=str(e),
            request_id=request_id
        )
        return jsonify(response.dict()), 500

