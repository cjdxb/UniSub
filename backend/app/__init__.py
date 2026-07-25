"""Flask application factory."""
import os
from flask import Flask

from .extensions import Session_ext, init_db


def create_app(config_override=None):
    """Create and configure the Flask application."""
    from .config import get_config

    app = Flask(__name__)
    app.config.from_object(get_config())

    if config_override:
        app.config.update(config_override)

    if app.config.get("SESSION_TYPE") == "filesystem":
        session_dir = app.config.get("SESSION_FILE_DIR", "./flask_session")
        os.makedirs(session_dir, exist_ok=True)

    # Initialize extensions
    Session_ext.init_app(app)
    init_db(app)

    # Keep untouched built-in defaults current while preserving administrator
    # edits and all user-created rules.
    from .services.setup_service import upgrade_system_defaults
    upgrade_system_defaults()

    # Register blueprints
    _register_blueprints(app)

    # Register global error handlers
    _register_error_handlers(app)

    # Register CLI commands (e.g. system initialization run at deploy time)
    from .cli import register_cli
    register_cli(app)

    return app


def _register_blueprints(app: Flask):
    from .api.health import bp as health_bp
    from .api.i18n import bp as i18n_bp
    from .api.setup import bp as setup_bp
    from .api.auth import bp as auth_bp
    from .api.source_subscriptions import bp as source_sub_bp
    from .api.conversions import bp as conversions_bp
    from .api.rules import bp as rules_bp
    from .api.user_settings import bp as user_settings_bp
    from .api.admin import bp as admin_bp
    from .api.subscription_output import bp as sub_output_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(i18n_bp)
    app.register_blueprint(setup_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(source_sub_bp)
    app.register_blueprint(conversions_bp)
    app.register_blueprint(rules_bp)
    app.register_blueprint(user_settings_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(sub_output_bp)


def _register_error_handlers(app: Flask):
    from .errors import error_response

    @app.errorhandler(404)
    def not_found(e):
        return error_response("NOT_FOUND", "error.notFound", status_code=404)

    @app.errorhandler(405)
    def method_not_allowed(e):
        return error_response("METHOD_NOT_ALLOWED", "error.methodNotAllowed", status_code=405)

    @app.errorhandler(500)
    def internal_error(e):
        return error_response("SERVER_ERROR", "error.serverError", status_code=500)
