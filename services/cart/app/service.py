import redis

from .extensions import get_redis
from .models import CartItem
from .clients.catalog import get_product

CART_TTL = 60 * 60

def set_product(cart_id: str, product_id: int, quantity: int) -> tuple[bool, str]:
    if quantity < 1:
        return False, "Количество должно быть положительным"

    product = get_product(product_id)
    if product is None:
        return False, "Товар не найден"

    if quantity > product.stock:
        return False, "Недостаточно товаров на складе"

    r = get_redis()
    cart = f"cart:{cart_id}"

    with r.pipeline(transaction=True) as pipe:
        pipe.hset(cart, str(product_id), quantity)
        pipe.expire(cart, CART_TTL)
        pipe.execute()

    return True, "Количество товара обновлено"

def get_cart(cart_id: str) -> dict[int, int]:
    r = get_redis()

    raw = r.hgetall(f"cart:{cart_id}")

    return {
        int(product_id): int(quantity)
        for product_id, quantity in raw.items()
    }

def build_cart(cart_id: str) -> tuple[list[CartItem], int]:
    items = []

    cart = get_cart(cart_id)

    for product_id, quantity in cart.items():
        product = get_product(product_id)

        if product is None:
            continue

        items.append(CartItem(product=product, quantity=quantity))

    total_cents = sum(item.subtotal_cents for item in items)
    return items, total_cents

def add_product(cart_id: str, product_id: int, quantity: int = 1) -> tuple[bool, str]:
    if quantity <= 0:
        return False, "Количество должно быть положительным"

    product = get_product(product_id)

    # TODO: None может и не быть, так как у нас происходит либо возвращение
    # объекта, либо генерация исключения
    if product is None:
        return False, "Товар не найден"

    r = get_redis()
    key = f"cart:{cart_id}"

    with r.pipeline(transaction=True) as pipe:
        while True:
            try:
                pipe.watch(key)

                old = int(pipe.hget(key, str(product_id)) or 0)
                new = old + quantity

                if new > product.stock:
                    pipe.unwatch()
                    return False, "Недостаточно товаров на складе"

                pipe.multi()
                pipe.hset(key, str(product_id), new)
                pipe.expire(key, CART_TTL)
                pipe.execute()

                break
            except redis.WatchError:
                continue

    return True, "Товар добавлен в корзину"

def remove_product(cart_id: str, product_id: int) -> int:
    # обязательно использовать hdel так как удаляем определенные поля
    return get_redis().hdel(f"cart:{cart_id}", str(product_id))

def remove_cart(cart_id: str) -> int:
    # здесь уже можно использовать delete, так как происходит удаление целой корзины
    return get_redis().delete(f"cart:{cart_id}")

def get_cart_count(cart_id: str) -> int:
    return sum(get_cart(cart_id).values())
