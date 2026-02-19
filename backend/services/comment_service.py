"""Comment service layer - orchestrates comment domain and repository."""
from typing import List

from ..domain.comment import Comment
from ..repositories.comment_repository import CommentRepository


class CommentService:
    """Service for comment operations."""

    def __init__(self, repository: CommentRepository):
        self.repository = repository

    def add_comment(self, incident_id: str, author_id: str, author_name: str, content: str) -> Comment:
        """Add a comment to an incident."""
        comment = Comment.create(
            incident_id=incident_id,
            author_id=author_id,
            author_name=author_name,
            content=content,
        )
        return self.repository.create(comment)

    def get_comments(self, incident_id: str) -> List[Comment]:
        """Get all comments for an incident."""
        return self.repository.get_by_incident_id(incident_id)

    def count_comments(self, incident_id: str) -> int:
        """Count comments for an incident."""
        return self.repository.count_by_incident_id(incident_id)
