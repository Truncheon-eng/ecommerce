from .extensions import db
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from typing import List
from dataclasses import dataclass

@dataclass
class Category(db.Model):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True)

    products: Mapped[List["Product"]] = relationship(
        back_populates="category",
        # TODO: подумать над использованием каскадного удаления
        # точнее, насколько оно релевантно в данном случае
        cascade="all, delete-orphan"
    )

@dataclass
class Product(db.Model):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text)
    price_cents: Mapped[int] = mapped_column(nullable=False)

    image_filename: Mapped[str] = mapped_column(String) # TODO: при добавленнии возможности загрузки задуматься об ограничении данного поля
    stock: Mapped[int] = mapped_column(nullable=False)

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id")
    )

    category: Mapped["Category"] = relationship(
        back_populates="products"
    )
