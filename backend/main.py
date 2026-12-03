
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel
from typing import List

# DATABASE
DATABASE_URL = "sqlite:///./slowbrew.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# DATABASE MODELS
class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String)
    price = Column(Float, nullable=False)
    stock = Column(Integer, default=50)


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    channel = Column(String, default="online")
    total = Column(Float, nullable=False)
    status = Column(String, default="placed")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)


Base.metadata.create_all(bind=engine)

# API
app = FastAPI(title="SLOWBREW API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# REQUEST SCHEMAS
class ProductCreate(BaseModel):
    name: str
    category: str
    price: float
    stock: int = 50


class CustomerCreate(BaseModel):
    name: str
    email: str


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int


class OrderCreate(BaseModel):
    customer_id: int
    channel: str = "online"
    items: List[OrderItemCreate]


# ROUTES
@app.get("/")
def home():
    return {"message": "Welcome to SLOWBREW API"}


@app.post("/products")
def add_product(product: ProductCreate, db: Session = Depends(get_db)):
    new_product = Product(**product.model_dump())
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product


@app.get("/products")
def get_products(db: Session = Depends(get_db)):
    return db.query(Product).all()

@app.delete("/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(product)
    db.commit()

    return {"message": "Product deleted successfully"}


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


@app.post("/orders")
def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    if order.channel not in ["online", "cafe"]:
        raise HTTPException(400, "Channel must be online or cafe")

    customer = db.query(Customer).filter(
        Customer.id == order.customer_id
    ).first()

    if not customer:
        raise HTTPException(404, "Customer not found")

    total = 0
    order_lines = []

    for item in order.items:
        product = db.query(Product).filter(
            Product.id == item.product_id
        ).first()

        if not product:
            raise HTTPException(404, f"Product {item.product_id} not found")

        if item.quantity <= 0 or product.stock < item.quantity:
            raise HTTPException(400, f"Invalid quantity or insufficient stock for {product.name}")

        total += product.price * item.quantity
        order_lines.append((product, item))

    new_order = Order(
        customer_id=order.customer_id,
        channel=order.channel,
        total=total
    )

    db.add(new_order)
    db.flush()

    for product, item in order_lines:
        db.add(OrderItem(
            order_id=new_order.id,
            product_id=product.id,
            quantity=item.quantity,
            price=product.price
        ))
        product.stock -= item.quantity

    db.commit()
    db.refresh(new_order)

    return {
        "message": "Order created successfully",
        "order_id": new_order.id,
        "channel": new_order.channel,
        "total": new_order.total
    }


@app.get("/orders")
def get_orders(db: Session = Depends(get_db)):
    return db.query(Order).all()


@app.get("/analytics/summary")
def analytics_summary(db: Session = Depends(get_db)):
    orders = db.query(Order).all()

    return {
        "total_orders": len(orders),
        "total_revenue": sum(order.total for order in orders),
        "online_revenue": sum(
            order.total for order in orders if order.channel == "online"
        ),
        "cafe_revenue": sum(
            order.total for order in orders if order.channel == "cafe"
        )
    }
