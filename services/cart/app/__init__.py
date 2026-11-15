import os

from flask import Flask
from .extensions import init_redis


def create_app():
    app = Flask(__name__)

    app.config["REDIS_URL"] = os.environ.get(
        "REDIS_URL",
        "redis://localhost:6379"
    )

    app.config["CATALOG_URL"] = os.environ.get(
        "CATALOG_URL",
        "http://localhost:8081"
    )

    app.config["MAX_CONNECTIONS"] = 20

    init_redis(app)

    from .routes import bp
    app.register_blueprint(bp)

    return app
