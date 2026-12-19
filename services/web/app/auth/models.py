from enum import Enum

from flask_login import UserMixin
from sqlalchemy import String, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
from werkzeug.security import (
    generate_password_hash,
    check_password_hash,
)

from app.extensions import db


class Role(str, Enum):
    USERS = "users"
    ADMIN = "admin"


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    username: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    role: Mapped[Role] = mapped_column(
        SAEnum(
            Role,
            name="user_role",
            values_callable=lambda cls: [
                member.value for member in cls
            ],
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
        ),
        default=Role.USERS,
        server_default=Role.USERS.value,
        nullable=False,
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(
            self.password_hash,
            password
        )
