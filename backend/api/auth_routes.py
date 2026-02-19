"""Authentication API route handlers."""
from flask import Blueprint, request, jsonify, g

from ..services.auth_service import AuthService
from ..repositories.user_repository import UserRepository
from ..domain.enums import UserRole
from ..domain.errors import (
    DomainError,
    AuthenticationError,
    AuthorizationError,
    DuplicateUserError,
    MissingRequiredFieldError,
)
from ..infrastructure.auth import auth_required, role_required
from ..infrastructure.request_context import get_request_id
from .schemas import (
    RegisterSchema,
    LoginSchema,
    AuthResponseSchema,
    UserResponseSchema,
    ErrorResponseSchema,
)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')


def get_auth_service() -> AuthService:
    """Get auth service instance."""
    session = g.db_session
    repository = UserRepository(session)
    return AuthService(repository)


def commit_session():
    """Commit the current database session."""
    try:
        g.db_session.commit()
    except Exception:
        g.db_session.rollback()
        raise


def _handle_auth_error(error: DomainError, request_id: str) -> tuple:
    """Convert auth domain error to HTTP response."""
    if isinstance(error, AuthenticationError):
        status_code = 401
    elif isinstance(error, AuthorizationError):
        status_code = 403
    elif isinstance(error, DuplicateUserError):
        status_code = 409
    elif isinstance(error, MissingRequiredFieldError):
        status_code = 400
    else:
        status_code = 400

    resp = ErrorResponseSchema(
        error=error.__class__.__name__,
        message=str(error),
        request_id=request_id,
    )
    return jsonify(resp.dict()), status_code


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user."""
    request_id = get_request_id()
    try:
        schema = RegisterSchema(**request.json)
        service = get_auth_service()
        result = service.register(
            username=schema.username,
            password=schema.password,
            role=UserRole(schema.role),
            display_name=schema.display_name,
        )
        commit_session()

        return jsonify(AuthResponseSchema(**result).dict()), 201
    except DomainError as e:
        return _handle_auth_error(e, request_id)
    except Exception as e:
        resp = ErrorResponseSchema(error='InternalError', message=str(e), request_id=request_id)
        return jsonify(resp.dict()), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """Log in an existing user."""
    request_id = get_request_id()
    try:
        schema = LoginSchema(**request.json)
        service = get_auth_service()
        result = service.login(schema.username, schema.password)

        return jsonify(AuthResponseSchema(**result).dict()), 200
    except DomainError as e:
        return _handle_auth_error(e, request_id)
    except Exception as e:
        resp = ErrorResponseSchema(error='InternalError', message=str(e), request_id=request_id)
        return jsonify(resp.dict()), 500


@auth_bp.route('/me', methods=['GET'])
@auth_required
def get_current_user():
    """Get the currently authenticated user."""
    request_id = get_request_id()
    try:
        service = get_auth_service()
        user = service.get_current_user(g.current_user_id)
        if not user:
            resp = ErrorResponseSchema(error='NotFoundError', message='User not found', request_id=request_id)
            return jsonify(resp.dict()), 404

        return jsonify(UserResponseSchema(**user.to_dict()).dict()), 200
    except Exception as e:
        resp = ErrorResponseSchema(error='InternalError', message=str(e), request_id=request_id)
        return jsonify(resp.dict()), 500


@auth_bp.route('/users', methods=['GET'])
@role_required(UserRole.ADMIN)
def list_users():
    """List all users (admin only)."""
    request_id = get_request_id()
    try:
        service = get_auth_service()
        users = service.list_users()
        return jsonify([UserResponseSchema(**u.to_dict()).dict() for u in users]), 200
    except Exception as e:
        resp = ErrorResponseSchema(error='InternalError', message=str(e), request_id=request_id)
        return jsonify(resp.dict()), 500
