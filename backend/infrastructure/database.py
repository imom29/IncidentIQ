"""Database configuration and session management."""
from flask import Flask
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


def init_db(app: Flask):
    """Initialize database connection."""
    config = app.config
    engine = create_engine(
        config['SQLALCHEMY_DATABASE_URI'],
        echo=config.get('SQLALCHEMY_ECHO', False)
    )
    
    app.db_session = scoped_session(
        sessionmaker(autocommit=False, autoflush=False, bind=engine)
    )
    
    Base.metadata.bind = engine
    Base.metadata.create_all(engine)
    
    @app.teardown_appcontext
    def shutdown_session(exception=None):
        app.db_session.remove()
    
    return engine

