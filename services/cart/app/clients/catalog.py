import requests

from urllib.parse import urljoin
from flask import current_app

from app.models import ProductDTO, CategoryDTO


class CatalogUnavailable(Exception):
    pass


def get_product(product_id: int) -> ProductDTO | None:
    base_url = f"{current_app.config["CATALOG_URL"]}/api/products/"

    try:
        response = requests.get(
            urljoin(base_url, str(product_id)),
            timeout=(1, 3)
        )

        if response.status_code == 404:
            return None
        

        response.raise_for_status()
        data = response.json()

        category = CategoryDTO(
            id=data["category"]["id"],
            name=data["category"]["name"],
            slug=data["category"]["slug"],
        )

        return ProductDTO(
            id=data["id"],
            name=data["name"],
            price_cents=data["price_cents"],
            stock=data["stock"],
            image_filename=data["image_filename"],
            category=category,
        )

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
    ) as exc:
        raise CatalogUnavailable(
            "Не удалось получить товар из Catalog"
        ) from exc
