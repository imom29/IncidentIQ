"""JWT token management and auth middleware."""
import jwt
from datetime import datetime, timedelta
from functools import wraps
from typing import Optional

from flask import request, g, current_app, jsonify

from ..domain.user import User
from ..domain.enums import UserRole
from ..domain.errors import AuthenticationError
from ..api.schemas import ErrorResponseSchema


JWT_ALGORITHM = "HS256"
TOKEN_EXPIRY_HOURS = 24


def generate_token(user: User) -> str:
    """Generate a JWT token for a user."""
    payload = {
        'user_id': user.user_id,
        'username': user.username,
        'role': user.role.value,
        'exp': datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS),
        'iat': datetime.utcnow(),
    }
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    try:
        return jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise AuthenticationError("Token has expired")
    except jwt.InvalidTokenError:
        raise AuthenticationError("Invalid token")


def _get_token_from_header() -> Optional[str]:
    """Extract Bearer token from Authorization header."""
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header[7:]
    return None


def auth_required(f):
    """Decorator: require a valid JWT token on the request."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = _get_token_from_header()
        if not token:
            resp = ErrorResponseSchema(
                error='AuthenticationError',
                message='Authorization token is required',
                request_id=getattr(g, 'request_id', None),
            )
            return jsonify(resp.dict()), 401

        try:
            payload = decode_token(token)
            g.current_user_id = payload['user_id']
            g.current_username = payload['username']
            g.current_role = UserRole(payload['role'])
        except AuthenticationError as e:
            resp = ErrorResponseSchema(
                error='AuthenticationError',
                message=str(e),
                request_id=getattr(g, 'request_id', None),
            )
            return jsonify(resp.dict()), 401

        return f(*args, **kwargs)
    return decorated


def role_required(*roles: UserRole):
    """Decorator factory: require the authenticated user to have one of the given roles."""
    def decorator(f):
        @wraps(f)
        @auth_required
        def decorated(*args, **kwargs):
            if g.current_role not in roles:
                resp = ErrorResponseSchema(
                    error='AuthorizationError',
                    message=f"Role '{g.current_role.value}' is not authorized for this action",
                    request_id=getattr(g, 'request_id', None),
                )
                return jsonify(resp.dict()), 403
            return f(*args, **kwargs)
        return decorated
    return decorator
