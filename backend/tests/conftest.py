"""Pytest configuration and fixtures."""
import pytest

from backend.app import create_app
from backend.infrastructure.database import init_db, Base


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app('testing')
    with app.app_context():
        init_db(app)
        Base.metadata.create_all(bind=app.db_session.bind)
        yield app
        Base.metadata.drop_all(bind=app.db_session.bind)


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def db_session(app):
    """Get database session."""
    return app.db_session

