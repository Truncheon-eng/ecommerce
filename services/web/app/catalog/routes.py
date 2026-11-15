import requests

from flask import request, abort, render_template, current_app
from app.cart.service import get_cart_count

from . import bp


def catalog_request(path: str):
    base_url = current_app.config["CATALOG_URL"].rstrip("/")

    try:
        # FIXME: убрать форматные строки из-за возможной LFI
        response = requests.get(
            f"{base_url}/{path}",
            timeout=(1,3) # connect_timeout=1 && read_timeout=3
        )

        if response.status_code == 404:
            abort(404)

        response.raise_for_status() # if we get 5xx -> generating an exception
        return response.json() # getting list or dict object from json

    except requests.RequestException:
        abort(503)

@bp.get("/products")
def list_products():
    search_query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    # может принимать несколько значений: featured, price_asc, price_desc, newest
    sort = request.args.get("sort", "featured").strip()

    # TODO: подумать над алгоритмом получения всех продуктов, если их будет много
    # TODO: подумать над тем, как нехардкодить пути до catalog сервиса
    products = catalog_request("/api/products")

    # TODO: подумать над алгоритмом получения всех , если их будет много
    # TODO: подумать над тем, как нехардкодить пути до catalog сервиса
    categories = catalog_request("/api/categories")

    # casefold - аналог lower при использовании unicode символов
    if search_query:
        products = [
            p for p in products
            if search_query.casefold() in 
            (p["name"] + " " + p["description"]).casefold()
        ]
    
    if category:
        products = [p for p in products if p["category"]["slug"] == category] 

    if sort == "price_asc":
        products.sort(key=lambda p: p["price_cents"])
    elif sort == "price_desc":
        products.sort(key=lambda p: p["price_cents"], reverse=True)
    elif sort == "newest":
        # TODO: быть может добавить метки времени, но только после того,
        # как введу механизм загрузки файлов
        products.reverse()

    return render_template(
        "catalog.html", products=products, categories=categories,
        search_query=search_query, current_category=category, sort=sort,
        cart_count=get_cart_count()
    )

@bp.get("/products/<int:id>")
def product_detail(id):
    # FIXME: убрать форматные строки из-за возможной LFI
    product = catalog_request(f"/api/products/{id}")
    return render_template(
        "product.html",
        product=product,
        cart_count=get_cart_count()
    )
