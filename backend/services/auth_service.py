"""Auth service layer - orchestrates user domain and repository."""
from typing import Optional

from ..domain.user import User
from ..domain.enums import UserRole
from ..domain.errors import AuthenticationError, DuplicateUserError
from ..repositories.user_repository import UserRepository
from ..infrastructure.auth import generate_token


class AuthService:
    """Service for authentication and user operations."""

    def __init__(self, repository: UserRepository):
        self.repository = repository

    def register(self, username: str, password: str, role: UserRole, display_name: Optional[str] = None) -> dict:
        """Register a new user and return user info with token."""
        existing = self.repository.get_by_username(username)
        if existing:
            raise DuplicateUserError(f"Username '{username}' is already taken")

        user = User.create(username, password, role, display_name)
        self.repository.create(user)

        token = generate_token(user)
        return {
            'user': user.to_dict(),
            'token': token,
        }

    def login(self, username: str, password: str) -> dict:
        """Authenticate user and return user info with token."""
        user = self.repository.get_by_username(username)
        if not user:
            raise AuthenticationError("Invalid username or password")

        user.authenticate(password)  # raises AuthenticationError on failure

        token = generate_token(user)
        return {
            'user': user.to_dict(),
            'token': token,
        }

    def get_current_user(self, user_id: str) -> Optional[User]:
        """Retrieve the current user by ID."""
        return self.repository.get_by_id(user_id)

    def list_users(self, skip: int = 0, limit: int = 100):
        """List all users (admin operation)."""
        return self.repository.get_all(skip=skip, limit=limit)
