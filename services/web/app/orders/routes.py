import secrets

# аналог dict, в рамках которого можно обращаться к полям, как к именам
from types import SimpleNamespace 

from flask import (
    flash,
    redirect,
    render_template,
    url_for,
    request,
    abort,
    session,
)

from . import bp
from .client import orders_request, OrdersUnavailable

from app.cart.service import (
    build_cart,
    get_cart_count,
    get_cart_id
)


@bp.get("/orders/new")
def checkout():
    items, total_cents = build_cart()

    if not items:
        flash("Корзина пуста", "warning")
        return redirect(url_for("cart.view_cart"))

    # TODO: выставляем номер заказа, если он ещё не ассоциирован с сессией
    session.setdefault("pending_order_id", secrets.token_urlsafe(18))

    return render_template(
        "checkout.html",
        items=items,
        total_cents=total_cents,
        cart_count=get_cart_count(),
        form_data={},
    )


@bp.post("/orders")
def create_order():
    items, total_cents = build_cart()

    if not items:
        return redirect(url_for("cart.view_cart"))

    form_data = {
        "customer_name": request.form.get("customer_name", ""),
        "email": request.form.get("email", ""),
        "phone": request.form.get("phone", ""),
        "comment": request.form.get("comment", ""),
    }

    if not all(
        form_data[key].strip()
        for key in ("customer_name", "email", "phone")
    ):
        flash("Заполни обязательные поля", "error")

        return render_template(
            "checkout.html",
            items=items,
            total_cents=total_cents,
            cart_count=get_cart_count(),
            form_data=form_data,
        ), 400

    public_id = session.setdefault(
        "pending_order_id",
        secrets.token_urlsafe(18)
    )

    response = orders_request(
        "POST",
        "/api/orders",
        json={
            "cart_id": get_cart_id(),
            "public_id": public_id,
        }
    )

    if response.status_code == 409:
        flash("Не удалось оформить заказ. Проверь корзину.", "error")
        return redirect(url_for("cart.view_cart"))

    if response.status_code not in (200, 201):
        raise OrdersUnavailable()

    session.pop("pending_order_id", None)

    return redirect(
        url_for(
            "orders.order_success",
            order_id=public_id
        )
    )


@bp.get("/orders/<string:order_id>")
def order_success(order_id):
    response = orders_request(
        "GET",
        f"/api/orders/{order_id}"
    )

    if response.status_code == 404:
        abort(404)

    if response.status_code != 200:
        raise OrdersUnavailable()

    data = response.json()

    order = SimpleNamespace(
        public_id=data["public_id"],
        total_cents=data["total_cents"],
        items=[
            SimpleNamespace(**item)
            for item in data["items"]
        ],
    )

    return render_template("order_success.html", order=order)
