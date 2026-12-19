from flask import Flask, render_template, redirect, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .extensions import csrf, login_manager, db
from .auth import init_auth

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    app.wsgi_app = ProxyFix(
        app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1
    )

    csrf.init_app(app)
    login_manager.init_app(app)
    db.init_app(app)

    init_auth(app)

    from .catalog import bp as catalog_bp
    from .cart import bp as cart_bp
    from .orders import bp as orders_bp
    from .admin import admin_bp

    app.register_blueprint(catalog_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(admin_bp)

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
