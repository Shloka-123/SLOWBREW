
from decimal import Decimal

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import SessionLocal
from models import (
    Customer,
    StoreProduct,
    Inventory,
    Order,
    OrderItem,
    InventoryMovement,
)

# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(title="SLOWBREW API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REQUEST SCHEMAS
# --------------------------------------------------

class ProductCreate(BaseModel):
    name: str
    category: str
    price: Decimal = Field(gt=0)
    stock: int = Field(default=50, ge=0)


class CustomerCreate(BaseModel):
    name: str
    email: str


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer_id: int
    channel: str = "online"
    items: list[OrderItemCreate]


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():
    return {"message": "Welcome to SLOWBREW API"}


# --------------------------------------------------
# STORE PRODUCTS
# --------------------------------------------------

@app.post("/products")
def add_product(product: ProductCreate, db: Session = Depends(get_db)):

    new_product = StoreProduct(
        name=product.name,
        category=product.category,
        price=product.price,
    )

    db.add(new_product)
    db.flush()

    db.add(Inventory(
        store_product_id=new_product.id,
        quantity_on_hand=product.stock,
        low_stock_threshold=10,
    ))

    db.commit()
    db.refresh(new_product)

    return {
        "id": new_product.id,
        "name": new_product.name,
        "category": new_product.category,
        "price": float(new_product.price),
        "stock": product.stock,
    }


@app.get("/products")
def get_products(db: Session = Depends(get_db)):

    products = (
        db.query(StoreProduct)
        .filter(StoreProduct.is_active == True)
        .all()
    )

    return [
        {
            "id": product.id,
            "name": product.name,
            "category": product.category,
            "price": float(product.price),
            "stock": (
                product.inventory.quantity_on_hand
                if product.inventory else 0
            ),
        }
        for product in products
    ]


@app.delete("/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):

    product = db.query(StoreProduct).filter(
        StoreProduct.id == product_id
    ).first()

    if not product:
        raise HTTPException(404, "Product not found")

    existing_order_item = db.query(OrderItem).filter(
        OrderItem.store_product_id == product_id
    ).first()

    if existing_order_item:
        product.is_active = False
        db.commit()
        return {"message": "Product deactivated successfully"}

    db.delete(product)
    db.commit()

    return {"message": "Product deleted successfully"}


# --------------------------------------------------
# CUSTOMERS
# --------------------------------------------------

@app.post("/customers")
def add_customer(customer: CustomerCreate, db: Session = Depends(get_db)):

    existing = db.query(Customer).filter(
        Customer.email == customer.email
    ).first()

    if existing:
        raise HTTPException(400, "Customer email already exists")

    new_customer = Customer(**customer.model_dump())

    db.add(new_customer)
    db.commit()
    db.refresh(new_customer)

    return new_customer


# --------------------------------------------------
# HISTORICAL / LEGACY ONLINE ORDERS
# --------------------------------------------------

@app.get("/orders")
def get_orders(db: Session = Depends(get_db)):
    return db.query(Order).order_by(Order.id.desc()).all()


@app.post("/orders")
def create_order(order: OrderCreate, db: Session = Depends(get_db)):

    if order.channel != "online":
        raise HTTPException(
            400,
            "This legacy endpoint currently supports online store orders only."
        )

    customer = db.query(Customer).filter(
        Customer.id == order.customer_id
    ).first()

    if not customer:
        raise HTTPException(404, "Customer not found")

    if not order.items:
        raise HTTPException(400, "An order must contain at least one item")

    order_lines = []
    total = Decimal("0.00")

    for item in order.items:

        product = db.query(StoreProduct).filter(
            StoreProduct.id == item.product_id,
            StoreProduct.is_active == True,
        ).first()

        if not product:
            raise HTTPException(
                404,
                f"Store product {item.product_id} not found"
            )

        if not product.inventory:
            raise HTTPException(
                400,
                f"Inventory not configured for {product.name}"
            )

        if product.inventory.quantity_on_hand < item.quantity:
            raise HTTPException(
                400,
                f"Insufficient stock for {product.name}"
            )

        total += product.price * item.quantity
        order_lines.append((product, item))

    try:
        new_order = Order(
            customer_id=customer.id,
            channel="online_store",
            fulfilment_type="delivery",
            guest_name=customer.name,
            total=total,
            status="placed",
        )

        db.add(new_order)
        db.flush()

        for product, item in order_lines:

            db.add(OrderItem(
                order_id=new_order.id,
                store_product_id=product.id,
                quantity=item.quantity,
                unit_price=product.price,
            ))

            product.inventory.quantity_on_hand -= item.quantity

            db.add(InventoryMovement(
                inventory_id=product.inventory.id,
                movement_type="sale",
                quantity_delta=-item.quantity,
                reason=f"Online order #{new_order.id}",
            ))

        db.commit()
        db.refresh(new_order)

        return {
            "message": "Order created successfully",
            "order_id": new_order.id,
            "channel": new_order.channel,
            "total": float(new_order.total),
        }

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# ANALYTICS SUMMARY
# --------------------------------------------------

@app.get("/analytics/summary")
def analytics_summary(db: Session = Depends(get_db)):

    orders = db.query(Order).all()

    return {
        "total_orders": len(orders),
        "total_revenue": sum(
            float(order.total) for order in orders
        ),
        "online_revenue": sum(
            float(order.total)
            for order in orders
            if order.channel == "online_store"
        ),
        "cafe_revenue": sum(
            float(order.total)
            for order in orders
            if order.channel == "cafe"
        ),
    }
