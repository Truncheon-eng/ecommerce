from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import select

from app.auth.decorators import role_required
from app.auth.models import Role, User
from app.extensions import db


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.get("/")
@login_required
@role_required(Role.ADMIN)
def index():
    # Select only the columns displayed in the panel, not password hashes.
    users = db.session.execute(
        select(User.id, User.username, User.role).order_by(User.id)
    ).all()

    return render_template("admin/index.html", users=users)
