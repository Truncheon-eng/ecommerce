from functools import wraps

from flask import abort
from flask_login import current_user

from .models import Role


def role_required(*allowed_roles: Role):
    """Authorize a request using the role loaded from the users database."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)

            if current_user.role not in allowed_roles:
                abort(403)

            return func(*args, **kwargs)

        return wrapper

    return decorator
