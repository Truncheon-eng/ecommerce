from dataclasses import dataclass

@dataclass(frozen=True)
class CategoryDTO:
    id: int
    name: str
    slug: str

@dataclass(frozen=True)
class ProductDTO:
    id: int
    name: str
    price_cents: int
    image_filename: str
    stock: int
    category: CategoryDTO

@dataclass
class CartItem:
    product: ProductDTO
    quantity: int

    @property
    def subtotal_cents(self):
        return self.product.price_cents * self.quantity

