from flask import Flask, render_template, request

from .config import Config
from .extensions import csrf, db, limiter, login_manager


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    app.instance_path and __import__("os").makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"
    limiter.init_app(app)
    limiter.storage_uri = app.config.get("RATELIMIT_STORAGE_URI", "memory://")

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from .routes.auth import auth_bp
    from .routes.dashboard import dashboard_bp
    from .routes.accounts import accounts_bp
    from .routes.transactions import transactions_bp
    from .routes.admin import admin_bp
    from .routes.ai import ai_bp
    from .routes.reports import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(reports_bp)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none';"
        )
        return response

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(429)
    def ratelimit_handler(error):
        return render_template("errors/429.html", message=str(error.description)), 429

    @app.context_processor
    def inject_request():
        from .permissions import ROLE_LABELS, ROLE_DESCRIPTIONS, PERMISSION_LABELS, ROLE_PERMISSIONS, ROLE_ORDER
        return {
            "current_path": request.path,
            "ROLE_LABELS": ROLE_LABELS,
            "ROLE_DESCRIPTIONS": ROLE_DESCRIPTIONS,
            "PERMISSION_LABELS": PERMISSION_LABELS,
            "ROLE_PERMISSIONS": ROLE_PERMISSIONS,
            "ROLE_ORDER": ROLE_ORDER,
        }

    return app
