
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    Date,
    Time,
    ForeignKey,
    Numeric,
    CheckConstraint,
    Text,
)
from sqlalchemy.orm import relationship

from database import Base


# 1. OPTIONAL CUSTOMER RECORDS
class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, nullable=False)

    orders = relationship("Order", back_populates="customer")


# 2. PACKAGED COFFEE PRODUCTS
class StoreProduct(Base):
    __tablename__ = "store_products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    category = Column(String(100))
    description = Column(Text)
    pack_size = Column(String(50))
    price = Column(Numeric(10, 2), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    inventory = relationship(
        "Inventory",
        back_populates="product",
        uselist=False,
        cascade="all, delete-orphan",
    )

    order_items = relationship(
        "OrderItem",
        back_populates="store_product",
    )


# 3. PREPARED CAFE DRINKS
class CafeMenuItem(Base):
    __tablename__ = "cafe_menu_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    category = Column(String(100))
    description = Column(Text)
    price = Column(Numeric(10, 2), nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)

    order_items = relationship(
        "OrderItem",
        back_populates="cafe_menu_item",
    )


# 4. INVENTORY — STORE PRODUCTS ONLY
class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    store_product_id = Column(
        Integer,
        ForeignKey("store_products.id"),
        unique=True,
        nullable=False,
    )
    quantity_on_hand = Column(Integer, default=0, nullable=False)
    low_stock_threshold = Column(Integer, default=10, nullable=False)

    product = relationship("StoreProduct", back_populates="inventory")
    movements = relationship(
        "InventoryMovement",
        back_populates="inventory",
    )


# 5. ORDERS
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)

    # cafe or online_store
    channel = Column(String(30), nullable=False)

    # dine_in, takeaway or delivery
    fulfilment_type = Column(String(30), nullable=False)

    guest_name = Column(String(150), nullable=False)
    phone = Column(String(30))

    table_number = Column(String(20))
    pickup_at = Column(DateTime)

    delivery_address = Column(Text)
    delivery_city = Column(String(100))
    delivery_postal_code = Column(String(20))

    total = Column(Numeric(10, 2), nullable=False)
    status = Column(String(30), default="placed", nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    customer = relationship("Customer", back_populates="orders")

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )


# 6. ORDER ITEMS
class OrderItem(Base):
    __tablename__ = "order_items"

    __table_args__ = (
        CheckConstraint(
            """
            (store_product_id IS NOT NULL AND cafe_menu_item_id IS NULL)
            OR
            (store_product_id IS NULL AND cafe_menu_item_id IS NOT NULL)
            """,
            name="ck_order_item_one_product_type",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)

    store_product_id = Column(
        Integer,
        ForeignKey("store_products.id"),
        nullable=True,
    )

    cafe_menu_item_id = Column(
        Integer,
        ForeignKey("cafe_menu_items.id"),
        nullable=True,
    )

    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)

    order = relationship("Order", back_populates="items")

    store_product = relationship(
        "StoreProduct",
        back_populates="order_items",
    )

    cafe_menu_item = relationship(
        "CafeMenuItem",
        back_populates="order_items",
    )


# 7. INVENTORY MOVEMENTS
class InventoryMovement(Base):
    __tablename__ = "inventory_movements"

    id = Column(Integer, primary_key=True, index=True)

    inventory_id = Column(
        Integer,
        ForeignKey("inventory.id"),
        nullable=False,
    )

    movement_type = Column(String(30), nullable=False)
    quantity_delta = Column(Integer, nullable=False)
    reason = Column(String(255))

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    inventory = relationship("Inventory", back_populates="movements")


# 8. ADMIN USERS
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="admin", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
