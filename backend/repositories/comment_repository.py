"""Comment repository for persistence operations."""
from typing import List
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.orm import Session

from ..infrastructure.database import Base
from ..domain.comment import Comment


class CommentModel(Base):
    """SQLAlchemy model for comments."""
    __tablename__ = 'comments'

    comment_id = Column(String(36), primary_key=True)
    incident_id = Column(String(36), nullable=False, index=True)
    author_id = Column(String(36), nullable=False)
    author_name = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False)


class CommentRepository:
    """Repository for comment persistence operations."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, comment: Comment) -> Comment:
        """Persist a new comment."""
        model = CommentModel(
            comment_id=comment.comment_id,
            incident_id=comment.incident_id,
            author_id=comment.author_id,
            author_name=comment.author_name,
            content=comment.content,
            created_at=comment.created_at,
        )
        self.session.add(model)
        self.session.flush()
        return comment

    def get_by_incident_id(self, incident_id: str) -> List[Comment]:
        """Get all comments for an incident, newest first."""
        models = (
            self.session.query(CommentModel)
            .filter_by(incident_id=incident_id)
            .order_by(CommentModel.created_at.asc())
            .all()
        )
        return [self._model_to_domain(m) for m in models]

    def count_by_incident_id(self, incident_id: str) -> int:
        """Count comments for an incident."""
        return (
            self.session.query(CommentModel)
            .filter_by(incident_id=incident_id)
            .count()
        )

    def _model_to_domain(self, model: CommentModel) -> Comment:
        """Convert SQLAlchemy model to domain entity."""
        return Comment(
            comment_id=model.comment_id,
            incident_id=model.incident_id,
            author_id=model.author_id,
            author_name=model.author_name,
            content=model.content,
            created_at=model.created_at,
        )
