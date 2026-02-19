"""Structured logging configuration."""
import logging
import sys
from datetime import datetime
from typing import Optional


def setup_logging(app):
    """Setup structured logging for the application."""
    log_level = logging.DEBUG if app.config.get('DEBUG') else logging.INFO
    
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    
    formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    
    app.logger.setLevel(log_level)
    app.logger.addHandler(handler)
    
    return app.logger


def log_structured(logger, level: str, message: str, request_id: Optional[str] = None, **kwargs):
    """Log a structured message with context."""
    log_data = {
        'message': message,
        'timestamp': datetime.utcnow().isoformat(),
        **kwargs
    }
    
    if request_id:
        log_data['request_id'] = request_id
    
    log_method = getattr(logger, level.lower(), logger.info)
    log_method(f"{message} | {log_data}")

