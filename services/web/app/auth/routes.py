from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user,
)

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db

from .models import User, Role
from .forms import RegistrationForm, LoginForm


auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect("/")

    form = RegistrationForm()

    if form.validate_on_submit():

        user = User(
            username=form.username.data.lower(),
            role=Role.USERS,
        )

        user.set_password(form.password.data)

        db.session.add(user)

        try:
            db.session.commit()

        except IntegrityError as exc:
            db.session.rollback()

            if getattr(exc.orig, "sqlstate", None) != "23505":
                raise

            return render_template(
                "auth/register.html",
                form=form,
                error="Username already exists",
            ), 409

        return redirect(url_for("auth.login"))

    return render_template(
        "auth/register.html",
        form=form,
    )

@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect("/")

    form = LoginForm()

    if form.validate_on_submit():

        user = db.session.scalar(
            select(User).where(
                User.username == form.username.data.lower()
            )
        )

        if user is not None and user.check_password(form.password.data):
            login_user(user)

            return redirect("/")

        return render_template(
            "auth/login.html",
            form=form,
            error="Invalid username or password",
        ), 401

    return render_template(
        "auth/login.html",
        form=form,
    )

@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
