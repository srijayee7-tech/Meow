"""
routes/dev2_sessions/__init__.py
Owned by: Backend Dev 2

Registers the dev2_sessions Blueprint and imports all route modules so
Flask sees the registered routes. app.py should import `dev2_sessions_bp`
from this package and call app.register_blueprint(dev2_sessions_bp).
"""

from flask import Blueprint

dev2_sessions_bp = Blueprint("dev2_sessions", __name__)

# Import route modules AFTER blueprint creation — each module attaches its
# routes to its own sub-blueprint, which we register onto the parent below.
from .booking_routes import booking_bp
from .cancel_routes import cancel_bp
from .resolution_routes import resolution_bp
from .session_routes import session_bp
from .rating_routes import rating_bp
from .report_routes import report_bp

dev2_sessions_bp.register_blueprint(booking_bp)
dev2_sessions_bp.register_blueprint(cancel_bp)
dev2_sessions_bp.register_blueprint(resolution_bp)
dev2_sessions_bp.register_blueprint(session_bp)
dev2_sessions_bp.register_blueprint(rating_bp)
dev2_sessions_bp.register_blueprint(report_bp)