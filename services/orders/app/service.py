import requests

from flask import current_app
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import Order, OrderItem
from .clients.cart import get_cart, clear_cart
from .events import publish_order_created


class EmptyCart(Exception):
    pass


class InvalidCart(Exception):
    pass


def find_order(public_id: str):
    return db.session.scalar(
        db.select(Order).where(Order.public_id == public_id)
    )


def serialize_order(order: Order) -> dict:
    return {
        "public_id": order.public_id,
        "total_cents": order.total_cents,
        "items": [
            {
                "product_name": item.product_name,
                "unit_price_cents": item.unit_price_cents,
                "quantity": item.quantity,
            }
            for item in order.items
        ],
    }


def create_order(cart_id: str, public_id: str) -> tuple[Order, bool]:
    # Повторный запрос не должен создавать второй заказ
    existing = find_order(public_id)

    if existing is not None:
        return existing, False

    # Получаем корзину через HTTP
    cart = get_cart(cart_id)
    raw_items = cart.get("items")

    if not isinstance(raw_items, list):
        raise InvalidCart("Invalid cart response")

    if not raw_items:
        raise EmptyCart()

    order_items = []
    total_cents = 0

    for item in raw_items:
        try:
            product = item["product"]

            name = product["name"]
            price = product["price_cents"]
            stock = product["stock"]
            quantity = item["quantity"]

            if (
                not isinstance(name, str)
                or not name
                or type(price) is not int
                or type(stock) is not int
                or type(quantity) is not int
                or price < 0
                or quantity < 1
                or quantity > stock
                or item.get("available", True) is False
            ):
                raise InvalidCart("Invalid or unavailable product")

        except (KeyError, TypeError) as exc:
            raise InvalidCart("Malformed cart item") from exc

        order_items.append(
            OrderItem(
                product_name=name,
                unit_price_cents=price,
                quantity=quantity,
            )
        )

        total_cents += price * quantity

    order = Order(public_id=public_id, total_cents=total_cents)
    order.items.extend(order_items)

    try:
        db.session.add(order)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        # Другой запрос мог создать заказ с тем же ID
        existing = find_order(public_id)
        if existing is not None:
            return existing, False

        raise
    except Exception:
        db.session.rollback()
        raise

    # TODO: подумать о более правильной обработке
    current_app.logger.warning("ORDER SAVED: %s", order.public_id)

    try:
        current_app.logger.warning("PUBLISHING EVENT: %s", order.public_id)
        publish_order_created(order)
        current_app.logger.warning("EVENT PUBLISHED: %s", order.public_id)
    except Exception:
        current_app.logger.exception(
            "Failed to publish order.created for %s",
            order.public_id,
        )

    # Заказ уже сохранён — очищаем корзину
    try:
        clear_cart(cart_id)
    except requests.RequestException:
        current_app.logger.exception(
            "Order %s saved, but cart cleanup failed",
            public_id
        )

    return order, True
