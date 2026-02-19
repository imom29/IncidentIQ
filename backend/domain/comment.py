"""Comment domain entity with business rules."""
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from .errors import MissingRequiredFieldError


@dataclass
class Comment:
    """Comment domain entity — immutable once created."""
    comment_id: str
    incident_id: str
    author_id: str
    author_name: str
    content: str
    created_at: datetime

    @classmethod
    def create(cls, incident_id: str, author_id: str, author_name: str, content: str) -> 'Comment':
        """Create a new comment with validation."""
        if not content or not content.strip():
            raise MissingRequiredFieldError("Comment content is required")
        if not incident_id:
            raise MissingRequiredFieldError("Incident ID is required for a comment")
        if not author_id:
            raise MissingRequiredFieldError("Author ID is required for a comment")

        return cls(
            comment_id=str(uuid4()),
            incident_id=incident_id,
            author_id=author_id,
            author_name=author_name or "Unknown",
            content=content.strip(),
            created_at=datetime.utcnow(),
        )

    def to_dict(self) -> dict:
        """Convert comment to dictionary."""
        return {
            'comment_id': self.comment_id,
            'incident_id': self.incident_id,
            'author_id': self.author_id,
            'author_name': self.author_name,
            'content': self.content,
            'created_at': self.created_at.isoformat(),
        }
