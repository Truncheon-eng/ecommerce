from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SubmitField,
)

from wtforms.validators import (
    InputRequired,
    Length,
    EqualTo,
    Regexp,
)


class RegistrationForm(FlaskForm):

    username = StringField(
        "Username",
        validators=[
            InputRequired(),
            Length(min=3, max=64),
            Regexp(r"^[A-Za-z0-9_.-]+\Z"),
        ],
    )

    password = PasswordField(
        "Password",
        validators=[
            InputRequired(),
            Length(min=12, max=128),
        ],
    )

    confirm_password = PasswordField(
        "Confirm password",
        validators=[
            InputRequired(),
            EqualTo("password"),
        ],
    )

    submit = SubmitField("Register")


class LoginForm(FlaskForm):

    username = StringField(
        "Username",
        validators=[
            InputRequired(),
            Length(max=64),
        ],
    )

    password = PasswordField(
        "Password",
        validators=[
            InputRequired(),
            Length(max=128),
        ],
    )

    submit = SubmitField("Login")
