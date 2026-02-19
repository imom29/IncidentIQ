"""User repository for persistence operations."""
from typing import Optional, List
from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import Session

from ..infrastructure.database import Base
from ..domain.user import User
from ..domain.enums import UserRole


class UserModel(Base):
    """SQLAlchemy model for users."""
    __tablename__ = 'users'

    user_id = Column(String(36), primary_key=True)
    username = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    salt = Column(String(64), nullable=False)
    role = Column(String(20), nullable=False)
    display_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)


class UserRepository:
    """Repository for user persistence operations."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, user: User) -> User:
        """Persist a new user."""
        model = UserModel(
            user_id=user.user_id,
            username=user.username,
            password_hash=user.password_hash,
            salt=user.salt,
            role=user.role.value,
            display_name=user.display_name,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
        self.session.add(model)
        self.session.flush()
        return user

    def get_by_id(self, user_id: str) -> Optional[User]:
        """Retrieve a user by ID."""
        model = self.session.query(UserModel).filter_by(user_id=user_id).first()
        if not model:
            return None
        return self._model_to_domain(model)

    def get_by_username(self, username: str) -> Optional[User]:
        """Retrieve a user by username."""
        model = self.session.query(UserModel).filter_by(username=username.lower()).first()
        if not model:
            return None
        return self._model_to_domain(model)

    def get_all(self, skip: int = 0, limit: int = 100) -> List[User]:
        """Retrieve all users with pagination."""
        models = self.session.query(UserModel).order_by(
            UserModel.created_at.desc()
        ).offset(skip).limit(limit).all()
        return [self._model_to_domain(m) for m in models]

    def get_by_role(self, role: UserRole) -> List[User]:
        """Retrieve all users with a specific role."""
        models = self.session.query(UserModel).filter_by(
            role=role.value
        ).order_by(UserModel.display_name).all()
        return [self._model_to_domain(m) for m in models]

    def get_by_display_name(self, display_name: str) -> Optional[User]:
        """Retrieve a user by display name (case-insensitive)."""
        from sqlalchemy import func
        model = self.session.query(UserModel).filter(
            func.lower(UserModel.display_name) == display_name.lower()
        ).first()
        if not model:
            # Fallback: try matching username
            model = self.session.query(UserModel).filter(
                func.lower(UserModel.username) == display_name.lower()
            ).first()
        if not model:
            return None
        return self._model_to_domain(model)

    def _model_to_domain(self, model: UserModel) -> User:
        """Convert SQLAlchemy model to domain entity."""
        return User(
            user_id=model.user_id,
            username=model.username,
            password_hash=model.password_hash,
            salt=model.salt,
            role=UserRole(model.role),
            display_name=model.display_name,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
