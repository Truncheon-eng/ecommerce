from flask import Flask, render_template, redirect, url_for

from .config import Config
from .extensions import csrf


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    csrf.init_app(app)

    from .catalog import bp as catalog_bp
    from .cart import bp as cart_bp
    from .orders import bp as orders_bp

    app.register_blueprint(catalog_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)

    @app.get("/")
    def index():
        return redirect(url_for("catalog.list_products"))

    @app.get("/health")
    def health():
        return {"status": "ok"}, 200

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("page404.html"), 404

    return app
