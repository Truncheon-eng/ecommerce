from flask import Blueprint, request, jsonify

from .service import (
    create_order,
    find_order,
    serialize_order,
    EmptyCart,
    InvalidCart
)

from .clients.cart import CartUnavailable

bp = Blueprint(
    "orders_api",
    __name__,
    url_prefix="/api"
)


@bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@bp.post("/orders")
def checkout():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    cart_id = data.get("cart_id")
    public_id = data.get("public_id")

    # TODO: быть может заменить магические константы на какие-то переменные
    if (
        not isinstance(cart_id, str)
        or not cart_id
        or len(cart_id) > 128
        or not isinstance(public_id, str)
        or len(public_id) < 12
        or len(public_id) > 64
    ):
        return jsonify({"error": "Invalid order request"}), 400

    try:
        order, created = create_order(cart_id, public_id)
    except EmptyCart:
        return jsonify({"error": "Cart is empty"}), 409
    except InvalidCart:
        return jsonify({"error": "Invalid cart contents"}), 409
    except CartUnavailable:
        return jsonify({"error": "Cart unavailable"}), 503

    return serialize_order(order), 201 if created else 200


@bp.get("/orders/<string:public_id>")
def get_order(public_id):
    order = find_order(public_id)

    if order is None:
        return jsonify({"error": "Order not found"}), 404

    return serialize_order(order), 200
