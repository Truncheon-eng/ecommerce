from flask import Flask
from .extensions import db
from .models import Product, Category
from .seed import CATEGORIES, PRODUCTS

import os


def create_app():
    app = Flask(__name__)

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        os.environ["DATABASE_URL"]
    )

    db.init_app(app)

    from .routes import bp
    app.register_blueprint(bp)

    @app.cli.command("init-db")
    def init_db():
        with app.app_context():
            db.create_all()

            try:
                # Создаём категории
                categories = {}

                for data in CATEGORIES:
                    category = db.session.scalar(
                        db.select(Category).where(
                            Category.slug == data["slug"]
                        )
                    )

                    if category is None:
                        category = Category(**data)
                        db.session.add(category)

                    categories[data["slug"]] = category

                db.session.flush()

                # Создаём товары
                for data in PRODUCTS:
                    existing = db.session.scalar(
                        db.select(Product.id).where(
                            Product.name == data["name"]
                        )
                    )

                    if existing is not None:
                        continue

                    product_data = data.copy()
                    category_slug = product_data.pop(
                        "category_slug"
                    )

                    product = Product(
                        **product_data,
                        category=categories[category_slug]
                    )

                    db.session.add(product)

                db.session.commit()

            except Exception:
                db.session.rollback()
                raise

            print("Catalog database initialized")

    #TODO: подумать о добавлении delete-db
    @app.cli.command("delete-db")
    def delete_db():
        db.drop_all()
        print("Catalog databases were deleted")
        return

    return app
