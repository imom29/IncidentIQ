"""Flask application factory."""
from flask import Flask, g, request
from flask_cors import CORS

from .config import config
from .infrastructure.database import init_db
from .infrastructure.logging import setup_logging, log_structured
from .infrastructure.request_context import get_request_id
from .api.routes import api_bp
from .api.auth_routes import auth_bp
from .api.notification_routes import notification_bp


def create_app(config_name='default'):
    """Create and configure Flask application."""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    CORS(app)
    setup_logging(app)
    init_db(app)
    
    # Register blueprints
    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(notification_bp)
    
    # Request context middleware
    @app.before_request
    def before_request():
        """Setup request context."""
        request_id = get_request_id()
        g.request_id = request_id
        g.db_session = app.db_session
        
        log_structured(
            app.logger,
            'info',
            f"Request started: {request.method} {request.path}",
            request_id=request_id
        )
    
    @app.after_request
    def after_request(response):
        """Log request completion."""
        request_id = getattr(g, 'request_id', None)
        log_structured(
            app.logger,
            'info',
            f"Request completed: {request.method} {request.path} - {response.status_code}",
            request_id=request_id
        )
        return response
    
    # Global error handler
    @app.errorhandler(Exception)
    def handle_error(error):
        """Global error handler."""
        request_id = getattr(g, 'request_id', None)
        
        log_structured(
            app.logger,
            'error',
            f"Unhandled error: {str(error)}",
            request_id=request_id,
            error_type=type(error).__name__
        )
        
        from .api.schemas import ErrorResponseSchema
        response = ErrorResponseSchema(
            error='InternalServerError',
            message='An unexpected error occurred',
            request_id=request_id
        )
        return response.dict(), 500
    
    return app


if __name__ == '__main__':
    app = create_app('development')
    app.run(debug=True, host='0.0.0.0', port=5000)

