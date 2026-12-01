from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from .database import Base, utcnow

# NOTE: secondary indexes and the full-text index are NOT declared here on purpose.
# They are created by app.search.ensure_indexes() *after* bulk loading, which is
# several times faster than maintaining them row-by-row while inserting millions of rows.


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    preferences = Column(Text, default="")
    events = relationship("Event", back_populates="user", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    name = Column(String(250), nullable=False)
    category = Column(String(100), nullable=False)
    subcategory = Column(String(100), default="")
    brand = Column(String(100), default="")
    price = Column(Float, nullable=False)          # selling price (INR)
    mrp = Column(Float, default=0)                 # list price, used for the discount badge
    rating = Column(Float, default=4.0)
    reviews = Column(Integer, default=0)           # number of ratings
    popularity = Column(Float, default=0)          # precomputed ranking score (see generator.popularity_score)
    description = Column(Text, default="")
    tags = Column(Text, default="")
    image = Column(String(500), default="")        # image URL
    stock = Column(Integer, default=100)
    events = relationship("Event", back_populates="product")


class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    event_type = Column(String(40), nullable=False)  # view/search/cart/purchase/rating
    value = Column(Float, default=1.0)
    query = Column(String(300), default="")
    created_at = Column(DateTime, default=utcnow)
    user = relationship("User", back_populates="events")
    product = relationship("Product", back_populates="events")


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    total = Column(Float, default=0)
    method = Column(String(20), default="card")
    status = Column(String(20), default="paid")
    address = Column(Text, default="")
    reference = Column(String(40), default="")
    created_at = Column(DateTime, default=utcnow)
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    name = Column(String(250))
    price = Column(Float)
    qty = Column(Integer, default=1)
    order = relationship("Order", back_populates="items")
