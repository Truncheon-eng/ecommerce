from app.extensions import db, login_manager

from .models import User
from .routes import auth_bp


@login_manager.user_loader
def load_user(user_id: str):
    try:
        return db.session.get(User, int(user_id))

    except (ValueError, TypeError):
        return None


def init_auth(app):
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)

    app.register_blueprint(auth_bp)
