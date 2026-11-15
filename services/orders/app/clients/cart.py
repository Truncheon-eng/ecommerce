import requests

from flask import current_app


class CartUnavailable(Exception):
    pass


def get_cart(cart_id: str) -> dict:
    base_url = current_app.config["CART_URL"]

    try:
        response = requests.get(
            f"{base_url}/api/carts/{cart_id}",
            timeout=(1, 3)
        )

        response.raise_for_status()
        return response.json()

    except (requests.RequestException, ValueError) as exc:
        raise CartUnavailable("Failed to retrieve cart") from exc


def clear_cart(cart_id: str) -> None:
    base_url = current_app.config["CART_URL"]

    response = requests.delete(
        f"{base_url}/api/carts/{cart_id}",
        timeout=(1, 3)
    )

    response.raise_for_status()
