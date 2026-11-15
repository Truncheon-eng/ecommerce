from flask import Blueprint, jsonify
from .extensions import db
from .models import Product, Category


bp = Blueprint(
        "api",
        __name__,
        url_prefix="/api"
)

def serialize_product(product: Product) -> dict:
    return {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "price_cents": product.price_cents,
            "image_filename": product.image_filename,
            "stock": product.stock,
            "category": {
                "id": product.category.id,
                "name": product.category.name,
                "slug": product.category.slug
            }
    }


def serialize_category(category: Category) -> dict:
    return {
            "id": category.id,
            "name": category.name,
            "slug": category.slug
    }

@bp.get("/products")
def list_products():
    products = db.session.execute(
        db.select(Product)
    ).scalars().all()

    return jsonify([
        serialize_product(product)
        for product in products
    ])

@bp.get("/products/<int:id>")
def product_detail(id):
    product = db.session.get(Product, id)
        
    if product is None:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(serialize_product(product))

@bp.get("/categories")
def list_categories():
    categories = db.session.execute(
        db.select(Category)
    ).scalars().all()

    return jsonify([
        serialize_category(category)
        for category in categories
    ])

@bp.get("/health")
def health():
    return jsonify({"status": "ok"}) 
