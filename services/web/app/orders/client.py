import requests

from flask import current_app

class OrdersUnavailable(Exception):
    pass


def orders_request(method, path, **kwargs):
    base_url = current_app.config["ORDERS_URL"]

    try:
        response = requests.request(
            method,
            f"{base_url}{path}",
            timeout=(1, 3),
            **kwargs,
        )

    except requests.RequestException as exc:
        raise OrdersUnavailable("Orders-service unavailable") from exc

    if response.status_code >= 500:
        raise OrdersUnavailable(
            f"Orders-service returned {response.status_code}"
        )

    return response
