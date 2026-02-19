"""Request context management."""
from flask import g, request
from uuid import uuid4


def get_request_id() -> str:
    """Get or create request ID for current request."""
    if not hasattr(g, 'request_id'):
        g.request_id = request.headers.get('X-Request-ID') or str(uuid4())
    return g.request_id

