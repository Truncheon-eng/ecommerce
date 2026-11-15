from dataclasses import asdict

from flask import Blueprint, request, jsonify
from redis.exceptions import RedisError

from .service import (
    build_cart,
    add_product,
    set_product,
    remove_product,
    remove_cart,
    get_cart_count
)

from .clients.catalog import CatalogUnavailable

bp = Blueprint(
        "cart_api",
        __name__,
        url_prefix="/api"
)


@bp.get("/health")
def health():
    return jsonify({"status": "ok"})

@bp.get("/carts/<cart_id>/count")
def cart_count(cart_id):
    try:
        count = get_cart_count(cart_id)
    except RedisError:
        return jsonify({"error": "Redis unavailable"}), 503

    return jsonify({"count": count}), 200

@bp.put("/carts/<cart_id>/items/<int:product_id>")
def update_item(cart_id, product_id):
    # не генерируем ошибку, если неверный Content-Type или неправильный формат данных
    data = request.get_json(silent=True) 
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    quantity = data.get("quantity")

    if type(quantity) is not int or quantity < 1:
        return jsonify({"error": "Invalid quantity"}), 400

    try:
        success, message = set_product(cart_id, product_id, quantity)
    except CatalogUnavailable:
        return jsonify({"error": "Catalog unavailable"}), 503
    except RedisError:
        return jsonify({"error": "Redis unavailable"}), 503

    # TODO: исправить проверку по сообщению "Товар не найден", так как
    # add_product в варианте с монолитом подразумевался, как status, message
    # где message - сообщение, которое необходимо передать в flash(...)
    if not success:
        status = 404 if message == "Товар не найден" else 409
        return jsonify({"error": message}), status

    return jsonify({"message": message}), 200

@bp.delete("/carts/<cart_id>/items/<int:product_id>")
def delete_item(cart_id, product_id):
    try:
        deleted = remove_product(cart_id, product_id)
    except RedisError:
        return jsonify({"error": "Redis unavailable"}), 503

    return jsonify({"deleted": deleted}), 200

@bp.delete("/carts/<cart_id>")
def delete_cart(cart_id):
    try:
        deleted = remove_cart(cart_id)
    except RedisError:
        return jsonify({"error": "Redis unavailable"}), 503

    return jsonify({"deleted": deleted}), 200

@bp.get("/carts/<cart_id>")
def view_cart(cart_id):
    try:
        items, total_cents = build_cart(cart_id)
    except CatalogUnavailable:
        return jsonify({"error": "Catalog unavailable"}), 503
    except RedisError:
        return jsonify({"error": "Redis unavailable"}), 503

    return jsonify({
        "items": [
            {
                **asdict(item), # получаем dict из объекта типа dataclass 
                "subtotal_cents": item.subtotal_cents,
                "available": item.quantity <= item.product.stock,
            }
            for item in items
        ],
        "total_cents": total_cents,
    }), 200


@bp.post("/carts/<cart_id>/items")
def add_item(cart_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    product_id = data.get("product_id")
    quantity = data.get("quantity", 1)

    if (
        type(product_id) is not int
        or type(quantity) is not int
        or product_id <= 0
        or quantity <= 0
    ):
        return jsonify({"error": "Invalid product_id or quantity"}), 400

    try:
        success, message = add_product(cart_id, product_id, quantity)
    except CatalogUnavailable:
        return jsonify({"error": "Catalog unavailable"}), 503
    except RedisError:
        return jsonify({"error": "Redis unavailable"}), 503

    # TODO: исправить проверку по сообщению "Товар не найден", так как
    # add_product в варианте с монолитом подразумевался, как status, message
    # где message - сообщение, которое необходимо передать в flash(...)
    if not success:
        status = 404 if message == "Товар не найден" else 409
        return jsonify({"error": message}), status

    return jsonify({"message": message}), 200
