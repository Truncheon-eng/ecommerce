import os

from flask import Flask
from .extensions import db


def create_app():
    app = Flask(__name__)
    
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
    app.config["CART_URL"] = os.getenv("CART_URL")
    db.init_app(app)

    from .routes import bp
    app.register_blueprint(bp)

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        print("Orders databases were created and initialized")
        return

    @app.cli.command("delete-db")
    def delete_db():
        db.drop_all()
        print("Orders databases were deleted")
        return

    return app
