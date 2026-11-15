from dataclasses import dataclass

@dataclass(frozen=True)
class CategoryView:
    name: str
    slug: str

@dataclass(frozen=True)
class ProductView:
    id: int
    name: str
    price_cents: int
    stock: int
    image_filename: str
    category: CategoryView

@dataclass
class CartItemView:
    product: ProductView
    quantity: int

    @property
    def subtotal_cents(self) -> int:
        return self.product.price_cents * self.quantity
