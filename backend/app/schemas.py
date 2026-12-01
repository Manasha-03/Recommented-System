from pydantic import BaseModel, ConfigDict
from typing import Optional


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    category: str
    subcategory: str = ""
    brand: str = ""
    price: float
    mrp: float = 0
    rating: float = 0
    reviews: int = 0
    description: str = ""
    tags: str = ""
    image: str = ""
    stock: int = 0


class ProductPage(BaseModel):
    items: list[ProductOut]
    has_more: bool
    next_offset: Optional[int] = None


class EventIn(BaseModel):
    user_id: int
    product_id: Optional[int] = None
    event_type: str
    value: float = 1.0
    query: str = ""


class ChatIn(BaseModel):
    user_id: int
    message: str


class ChatOut(BaseModel):
    reply: str
    products: list[ProductOut] = []


class CartLine(BaseModel):
    product_id: int
    qty: int = 1


class CheckoutIn(BaseModel):
    user_id: int
    items: list[CartLine]
    method: str  # card | upi | cod | netbanking
    address: str = ""
    card_number: str = ""
    card_expiry: str = ""
    card_cvv: str = ""
    upi_id: str = ""
    bank: str = ""
