"""User domain entity with business rules."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from uuid import uuid4
import hashlib
import secrets

from .enums import UserRole
from .errors import (
    AuthenticationError,
    AuthorizationError,
    MissingRequiredFieldError,
    DuplicateUserError,
)


def _hash_password(password: str, salt: str) -> str:
    """Hash a password with salt using SHA-256."""
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


@dataclass
class User:
    """User domain entity."""
    user_id: str
    username: str
    password_hash: str
    salt: str
    role: UserRole
    created_at: datetime
    updated_at: datetime
    display_name: Optional[str] = None

    @classmethod
    def create(cls, username: str, password: str, role: UserRole, display_name: Optional[str] = None) -> 'User':
        """Create a new user with validated fields."""
        if not username or not username.strip():
            raise MissingRequiredFieldError("Username is required")
        if not password or len(password) < 6:
            raise MissingRequiredFieldError("Password must be at least 6 characters")
        if role not in UserRole:
            raise MissingRequiredFieldError("Valid role is required")

        now = datetime.utcnow()
        salt = secrets.token_hex(16)
        password_hash = _hash_password(password, salt)

        return cls(
            user_id=str(uuid4()),
            username=username.strip().lower(),
            password_hash=password_hash,
            salt=salt,
            role=role,
            created_at=now,
            updated_at=now,
            display_name=display_name or username,
        )

    def verify_password(self, password: str) -> bool:
        """Verify a password against the stored hash."""
        return _hash_password(password, self.salt) == self.password_hash

    def authenticate(self, password: str) -> None:
        """Authenticate user; raises on failure."""
        if not self.verify_password(password):
            raise AuthenticationError("Invalid username or password")

    def has_role(self, *roles: UserRole) -> bool:
        """Check if user has one of the given roles."""
        return self.role in roles

    def require_role(self, *roles: UserRole) -> None:
        """Enforce that the user has one of the given roles; raises on failure."""
        if not self.has_role(*roles):
            raise AuthorizationError(
                f"Role '{self.role.value}' is not authorized. Required: {[r.value for r in roles]}"
            )

    def to_dict(self) -> dict:
        """Convert user to a safe dictionary (no password info)."""
        return {
            'user_id': self.user_id,
            'username': self.username,
            'role': self.role.value,
            'display_name': self.display_name,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }
