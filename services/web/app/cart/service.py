import secrets
import requests

from flask import current_app, session

from .dto import (
    CategoryView,
    ProductView,
    CartItemView,
)


class CartServiceUnavailable(Exception):
    pass

def get_cart_id() -> str:
    if "cart_id" not in session:
        session["cart_id"] = secrets.token_urlsafe(24)

    session.permanent = True
    return session["cart_id"]


def _request(method: str, path: str, **kwargs):
    base_url = current_app.config["CART_URL"].rstrip("/")

    try:
        response = requests.request(
            method,
            f"{base_url}{path}",
            timeout=(1, 3),
            **kwargs,
        )
    except requests.RequestException as exc:
        raise CartServiceUnavailable(
            "Не удалось подключиться к Cart-service"
        ) from exc

    if response.status_code >= 500:
        raise CartServiceUnavailable(f"Cart-service вернул {response.status_code}: \"{response.json()["error"]}\"")

    return response


def _get_json(response):
    try:
        return response.json()
    except ValueError as exc:
        raise CartServiceUnavailable("Некорректный JSON от Cart-service") from exc

def build_cart() -> tuple[list[CartItemView], int]:
    cart_id = get_cart_id()

    response = _request("GET", f"/api/carts/{cart_id}")

    if response.status_code != 200:
        raise CartServiceUnavailable()

    data = _get_json(response)
    items = []

    for raw_item in data["items"]:
        raw_product = raw_item["product"]
        raw_category = raw_product["category"]

        category = CategoryView(
            name=raw_category["name"],
            slug=raw_category["slug"]
        )

        product = ProductView(
            id=raw_product["id"],
            name=raw_product["name"],
            price_cents=raw_product["price_cents"],
            stock=raw_product["stock"],
            image_filename=raw_product["image_filename"],
            category=category,
        )

        items.append(
            CartItemView(
                product=product,
                quantity=raw_item["quantity"]
            )
        )

    return items, data["total_cents"]


def get_cart_count() -> int:
    cart_id = get_cart_id()

    response = _request(
        "GET",
        f"/api/carts/{cart_id}/count"
    )

    if response.status_code != 200:
        raise CartServiceUnavailable()

    return _get_json(response)["count"]


def _mutation_result(response) -> tuple[bool, str]:
    data = _get_json(response)

    if response.status_code == 200:
        return True, data["message"]

    if response.status_code in (400, 404, 409):
        return False, data.get("error", "Ошибка операции")

    raise CartServiceUnavailable(
        f"Непредвиденный HTTP статус: {response.status_code}"
    )


def add_product(cart_id: str, product_id: int, quantity: int = 1) -> tuple[bool, str]:
    response = _request(
        "POST",
        f"/api/carts/{cart_id}/items",
        json={
            "product_id": product_id,
            "quantity": quantity,
        }
    )

    return _mutation_result(response)


def set_product(cart_id: str, product_id: int, quantity: int) -> tuple[bool, str]:
    response = _request(
        "PUT",
        f"/api/carts/{cart_id}/items/{product_id}",
        json={"quantity": quantity}
    )
    return _mutation_result(response)


def remove_product(cart_id: str, product_id: int) -> int:
    response = _request(
        "DELETE",
        f"/api/carts/{cart_id}/items/{product_id}"
    )

    if response.status_code != 200:
        raise CartServiceUnavailable()

    return _get_json(response)["deleted"]


def remove_cart(cart_id: str) -> int:
    response = _request(
        "DELETE",
        f"/api/carts/{cart_id}"
    )

    if response.status_code != 200:
        raise CartServiceUnavailable()

    return _get_json(response)["deleted"]
