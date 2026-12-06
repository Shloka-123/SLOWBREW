
from decimal import Decimal
from datetime import datetime
from datetime import date, datetime,timedelta
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import SessionLocal
from models import (
    Customer,
    StoreProduct,
    CafeMenuItem,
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

class StoreProductUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    category: str
    description: str = ""
    pack_size: str
    price: Decimal = Field(gt=0)
    is_active: bool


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


# CAFE ORDER SCHEMAS

class CafeOrderItemCreate(BaseModel):
    menu_item_id: int
    quantity: int = Field(gt=0)


class CafeMenuItemCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    category: str
    description: str = ""
    price: Decimal = Field(gt=0)

class CafeMenuItemUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    category: str
    description: str = ""
    price: Decimal = Field(gt=0)
    is_available: bool


class DineInOrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=150)
    table_number: str = Field(min_length=1, max_length=20)
    items: list[CafeOrderItemCreate] = Field(min_length=1)


class TakeawayOrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=150)
    phone: str = Field(min_length=10, max_length=30)
    pickup_at: datetime
    items: list[CafeOrderItemCreate] = Field(min_length=1)
# ONLINE STORE ORDER SCHEMAS

class StoreOrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class OnlineStoreOrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=150)
    phone: str = Field(min_length=10, max_length=30)
    delivery_address: str = Field(min_length=5)
    delivery_city: str = Field(min_length=2, max_length=100)
    delivery_postal_code: str = Field(min_length=4, max_length=20)
    items: list[StoreOrderItemCreate] = Field(min_length=1)

class RestockRequest(BaseModel):
    quantity: int = Field(gt=0)
    reason: str = Field(min_length=3, max_length=255)
class InventoryAdjustmentRequest(BaseModel):
    quantity_delta: int
    reason: str = Field(min_length=3, max_length=255)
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


@app.put("/products/{product_id}")
def update_store_product(
    product_id: int,
    product_data: StoreProductUpdate,
    db: Session = Depends(get_db)
):
    product = db.query(StoreProduct).filter(
        StoreProduct.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Store product not found"
        )

    product.name = product_data.name
    product.category = product_data.category
    product.description = product_data.description
    product.pack_size = product_data.pack_size
    product.price = product_data.price
    product.is_active = product_data.is_active

    db.commit()
    db.refresh(product)

    return {
        "message": "Store product updated successfully",
        "id": product.id,
        "name": product.name,
        "category": product.category,
        "description": product.description,
        "pack_size": product.pack_size,
        "price": float(product.price),
        "is_active": product.is_active
    }

@app.patch("/products/{product_id}/availability")
def update_store_product_availability(
    product_id: int,
    is_active: bool,
    db: Session = Depends(get_db)
):
    product = db.query(StoreProduct).filter(
        StoreProduct.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Store product not found"
        )

    product.is_active = is_active

    db.commit()
    db.refresh(product)

    return {
        "message": "Store product availability updated",
        "id": product.id,
        "name": product.name,
        "is_active": product.is_active
    }

@app.get("/inventory")
def get_inventory(db: Session = Depends(get_db)):
    inventory_records = db.query(Inventory).all()

    return [
        {
            "product_id": record.store_product_id,
            "product_name": record.product.name,
            "quantity_on_hand": record.quantity_on_hand,
            "low_stock_threshold": record.low_stock_threshold,
            "is_low_stock": (
                record.quantity_on_hand <= record.low_stock_threshold
            )
        }
        for record in inventory_records
    ]

@app.post("/inventory/{product_id}/restock")
def restock_product(
    product_id: int,
    restock: RestockRequest,
    db: Session = Depends(get_db)
):
    inventory = db.query(Inventory).filter(
        Inventory.store_product_id == product_id
    ).first()

    if not inventory:
        raise HTTPException(
            status_code=404,
            detail="Inventory record not found"
        )

    try:
        inventory.quantity_on_hand += restock.quantity

        movement = InventoryMovement(
            inventory_id=inventory.id,
            movement_type="restock",
            quantity_delta=restock.quantity,
            reason=restock.reason
        )

        db.add(movement)
        db.commit()
        db.refresh(inventory)

        return {
            "message": "Inventory restocked successfully",
            "product_id": product_id,
            "quantity_added": restock.quantity,
            "quantity_on_hand": inventory.quantity_on_hand
        }

    except Exception:
        db.rollback()
        raise
@app.patch("/inventory/{product_id}/adjust")
def adjust_inventory(
    product_id: int,
    adjustment: InventoryAdjustmentRequest,
    db: Session = Depends(get_db)
):
    inventory = (
        db.query(Inventory)
        .filter(Inventory.store_product_id == product_id)
        .with_for_update()
        .first()
    )

    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory record not found")

    if adjustment.quantity_delta == 0:
        raise HTTPException(status_code=400, detail="Adjustment cannot be zero")

    new_quantity = inventory.quantity_on_hand + adjustment.quantity_delta

    if new_quantity < 0:
        raise HTTPException(status_code=400, detail="Adjustment would make stock negative")

    try:
        inventory.quantity_on_hand = new_quantity

        movement = InventoryMovement(
            inventory_id=inventory.id,
            movement_type="adjustment",
            quantity_delta=adjustment.quantity_delta,
            reason=adjustment.reason
        )

        db.add(movement)
        db.commit()
        db.refresh(inventory)

        return {
            "message": "Inventory adjusted successfully",
            "product_id": product_id,
            "quantity_delta": adjustment.quantity_delta,
            "quantity_on_hand": inventory.quantity_on_hand
        }

    except Exception:
        db.rollback()
        raise
@app.get("/inventory/low-stock")
def get_low_stock_products(db: Session = Depends(get_db)):
    inventory_records = (
        db.query(Inventory)
        .join(StoreProduct)
        .filter(StoreProduct.is_active == True)
        .filter(
            Inventory.quantity_on_hand <= Inventory.low_stock_threshold
        )
        .all()
    )

    return [
        {
            "product_id": record.store_product_id,
            "product_name": record.product.name,
            "quantity_on_hand": record.quantity_on_hand,
            "low_stock_threshold": record.low_stock_threshold
        }
        for record in inventory_records
    ]
@app.get("/analytics/inventory")
def inventory_analytics(db: Session = Depends(get_db)):

    inventory_records = (
        db.query(Inventory)
        .join(StoreProduct)
        .filter(StoreProduct.is_active == True)
        .all()
    )

    total_products = len(inventory_records)

    total_stock = sum(
        record.quantity_on_hand for record in inventory_records
    )

    low_stock_products = [
        {
            "product_id": record.store_product_id,
            "product_name": record.product.name,
            "quantity_on_hand": record.quantity_on_hand,
            "low_stock_threshold": record.low_stock_threshold
        }
        for record in inventory_records
        if record.quantity_on_hand <= record.low_stock_threshold
    ]

    return {
        "total_active_products": total_products,
        "total_stock_units": total_stock,
        "low_stock_count": len(low_stock_products),
        "low_stock_products": low_stock_products
    }
@app.get("/inventory/{product_id}/movements")
def get_inventory_movements(
    product_id: int,
    db: Session = Depends(get_db)
):
    inventory = (
        db.query(Inventory)
        .filter(Inventory.store_product_id == product_id)
        .first()
    )

    if not inventory:
        raise HTTPException(
            status_code=404,
            detail="Inventory record not found"
        )

    movements = (
        db.query(InventoryMovement)
        .filter(InventoryMovement.inventory_id == inventory.id)
        .order_by(InventoryMovement.id.desc())
        .all()
    )

    return [
        {
            "movement_id": movement.id,
            "movement_type": movement.movement_type,
            "quantity_delta": movement.quantity_delta,
            "reason": movement.reason,
            "created_at": movement.created_at
        }
        for movement in movements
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
# CAFE MENU
# --------------------------------------------------

@app.post("/cafe/menu-items")
def add_cafe_menu_item(
    item: CafeMenuItemCreate,
    db: Session = Depends(get_db)
):
    new_item = CafeMenuItem(
        name=item.name,
        category=item.category,
        description=item.description,
        price=item.price,
        is_available=True
    )

    db.add(new_item)
    db.commit()
    db.refresh(new_item)

    return {
        "id": new_item.id,
        "name": new_item.name,
        "category": new_item.category,
        "description": new_item.description,
        "price": float(new_item.price),
        "is_available": new_item.is_available
    }

@app.put("/cafe/menu-items/{item_id}")
def update_cafe_menu_item(
    item_id: int,
    item: CafeMenuItemUpdate,
    db: Session = Depends(get_db)
):
    menu_item = db.query(CafeMenuItem).filter(
        CafeMenuItem.id == item_id
    ).first()

    if not menu_item:
        raise HTTPException(
            status_code=404,
            detail="Cafe menu item not found"
        )

    menu_item.name = item.name
    menu_item.category = item.category
    menu_item.description = item.description
    menu_item.price = item.price
    menu_item.is_available = item.is_available

    db.commit()
    db.refresh(menu_item)

    return {
        "message": "Cafe menu item updated successfully",
        "id": menu_item.id,
        "name": menu_item.name,
        "category": menu_item.category,
        "description": menu_item.description,
        "price": float(menu_item.price),
        "is_available": menu_item.is_available
    }

@app.patch("/cafe/menu-items/{item_id}/availability")
def update_cafe_menu_availability(
    item_id: int,
    is_available: bool,
    db: Session = Depends(get_db)
):
    menu_item = db.query(CafeMenuItem).filter(
        CafeMenuItem.id == item_id
    ).first()

    if not menu_item:
        raise HTTPException(
            status_code=404,
            detail="Cafe menu item not found"
        )

    menu_item.is_available = is_available

    db.commit()
    db.refresh(menu_item)

    return {
        "message": "Cafe menu availability updated",
        "id": menu_item.id,
        "name": menu_item.name,
        "is_available": menu_item.is_available
    }


@app.get("/cafe/menu-items")
def get_cafe_menu(db: Session = Depends(get_db)):
    items = db.query(CafeMenuItem).filter(
        CafeMenuItem.is_available == True
    ).all()

    return [
        {
            "id": item.id,
            "name": item.name,
            "category": item.category,
            "description": item.description,
            "price": float(item.price),
            "is_available": item.is_available
        }
        for item in items
    ]
# --------------------------------------------------
# CAFE DINE-IN ORDERS
# --------------------------------------------------

@app.post("/cafe/orders/dine-in")
def create_dine_in_order(
    order: DineInOrderCreate,
    db: Session = Depends(get_db)
):
    order_lines = []
    total = Decimal("0.00")

    for item in order.items:

        menu_item = db.query(CafeMenuItem).filter(
            CafeMenuItem.id == item.menu_item_id,
            CafeMenuItem.is_available == True
        ).first()

        if not menu_item:
            raise HTTPException(
                404,
                f"Cafe menu item {item.menu_item_id} not found or unavailable"
            )

        total += menu_item.price * item.quantity
        order_lines.append((menu_item, item))

    try:
        new_order = Order(
            channel="cafe",
            fulfilment_type="dine_in",
            guest_name=order.customer_name,
            table_number=order.table_number,
            total=total,
            status="placed"
        )

        db.add(new_order)
        db.flush()

        for menu_item, item in order_lines:
            db.add(OrderItem(
                order_id=new_order.id,
                cafe_menu_item_id=menu_item.id,
                store_product_id=None,
                quantity=item.quantity,
                unit_price=menu_item.price
            ))

        db.commit()
        db.refresh(new_order)

        return {
            "message": "Dine-in order placed successfully",
            "order_id": new_order.id,
            "channel": new_order.channel,
            "fulfilment_type": new_order.fulfilment_type,
            "table_number": new_order.table_number,
            "total": float(new_order.total)
        }

    except Exception:
        db.rollback()
        raise
# --------------------------------------------------
# CAFE TAKEAWAY ORDERS
# --------------------------------------------------

@app.post("/cafe/orders/takeaway")
def create_takeaway_order(
    order: TakeawayOrderCreate,
    db: Session = Depends(get_db)
):
    if order.pickup_at <= datetime.now():
        raise HTTPException(
            400,
            "Pickup time must be in the future"
        )

    order_lines = []
    total = Decimal("0.00")

    for item in order.items:
        menu_item = db.query(CafeMenuItem).filter(
            CafeMenuItem.id == item.menu_item_id,
            CafeMenuItem.is_available == True
        ).first()

        if not menu_item:
            raise HTTPException(
                404,
                f"Cafe menu item {item.menu_item_id} not found or unavailable"
            )

        total += menu_item.price * item.quantity
        order_lines.append((menu_item, item))

    try:
        new_order = Order(
            channel="cafe",
            fulfilment_type="takeaway",
            guest_name=order.customer_name,
            phone=order.phone,
            pickup_at=order.pickup_at,
            total=total,
            status="placed"
        )

        db.add(new_order)
        db.flush()

        for menu_item, item in order_lines:
            db.add(OrderItem(
                order_id=new_order.id,
                cafe_menu_item_id=menu_item.id,
                store_product_id=None,
                quantity=item.quantity,
                unit_price=menu_item.price
            ))

        db.commit()
        db.refresh(new_order)

        return {
            "message": "Takeaway order placed successfully",
            "order_id": new_order.id,
            "channel": new_order.channel,
            "fulfilment_type": new_order.fulfilment_type,
            "pickup_at": new_order.pickup_at,
            "total": float(new_order.total)
        }

    except Exception:
        db.rollback()
        raise 
# --------------------------------------------------
# HISTORICAL / LEGACY ONLINE ORDERS
# --------------------------------------------------


@app.get("/orders")
def get_orders(
    channel: str | None = None,
    fulfilment_type: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(Order)

    if channel:
        query = query.filter(Order.channel == channel)

    if fulfilment_type:
        query = query.filter(Order.fulfilment_type == fulfilment_type)

    if status:
        query = query.filter(Order.status == status)

    orders = query.order_by(Order.id.desc()).all()

    return orders

@app.get("/orders/{order_id}")
def get_order_details(
    order_id: int,
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    items = []

    for item in order.items:
        product_name = None

        if item.store_product:
            product_name = item.store_product.name
        elif item.cafe_menu_item:
            product_name = item.cafe_menu_item.name

        items.append({
            "product_name": product_name,
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
            "subtotal": float(item.unit_price * item.quantity)
        })

    return {
        "order_id": order.id,
        "channel": order.channel,
        "fulfilment_type": order.fulfilment_type,
        "customer_name": order.guest_name,
        "phone": order.phone,
        "table_number": order.table_number,
        "pickup_at": order.pickup_at,
        "delivery_address": order.delivery_address,
        "delivery_city": order.delivery_city,
        "delivery_postal_code": order.delivery_postal_code,
        "total": float(order.total),
        "status": order.status,
        "created_at": order.created_at,
        "items": items
    }

class OrderStatusUpdate(BaseModel):
    status: str



@app.patch("/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    update: OrderStatusUpdate,
    db: Session = Depends(get_db)
):
    allowed_statuses = [
        "placed",
        "preparing",
        "ready",
        "completed",
        "cancelled"
    ]

    if update.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid order status"
        )

    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    allowed_transitions = {
        "placed": ["preparing", "cancelled"],
        "preparing": ["ready", "cancelled"],
        "ready": ["completed"],
        "completed": [],
        "cancelled": []
    }

    if update.status not in allowed_transitions.get(order.status, []):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change status from {order.status} to {update.status}"
        )

    order.status = update.status

    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated successfully",
        "order_id": order.id,
        "status": order.status
    }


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
# ONLINE STORE CHECKOUT
# --------------------------------------------------

@app.post("/store/orders")
def create_store_order(
    order: OnlineStoreOrderCreate,
    db: Session = Depends(get_db)
):
    product_ids = [item.product_id for item in order.items]

    if len(product_ids) != len(set(product_ids)):
        raise HTTPException(
            status_code=400,
            detail="Each store product can appear only once in an order."
        )
    order_lines = []
    total = Decimal("0.00")

    for item in order.items:

        product = db.query(StoreProduct).filter(
            StoreProduct.id == item.product_id,
            StoreProduct.is_active == True
        ).with_for_update().first()

        if not product:
            raise HTTPException(
                404,
                f"Store product {item.product_id} not found or unavailable"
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
            channel="online_store",
            fulfilment_type="delivery",
            guest_name=order.customer_name,
            phone=order.phone,
            delivery_address=order.delivery_address,
            delivery_city=order.delivery_city,
            delivery_postal_code=order.delivery_postal_code,
            total=total,
            status="placed"
        )

        db.add(new_order)
        db.flush()

        for product, item in order_lines:

            db.add(OrderItem(
                order_id=new_order.id,
                store_product_id=product.id,
                cafe_menu_item_id=None,
                quantity=item.quantity,
                unit_price=product.price
            ))

            product.inventory.quantity_on_hand -= item.quantity

            db.add(InventoryMovement(
                inventory_id=product.inventory.id,
                movement_type="sale",
                quantity_delta=-item.quantity,
                reason=f"Online store order #{new_order.id}"
            ))

        db.commit()
        db.refresh(new_order)

        return {
            "message": "Online store order placed successfully",
            "order_id": new_order.id,
            "channel": new_order.channel,
            "fulfilment_type": new_order.fulfilment_type,
            "total": float(new_order.total),
            "status": new_order.status
        }

    except Exception:
        db.rollback()
        raise
# --------------------------------------------------
# ANALYTICS SUMMARY
# --------------------------------------------------


@app.get("/analytics/summary")
def analytics_summary(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db)
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date"
        )

    query = db.query(Order).filter(
        Order.status != "cancelled"
    )
    if start_date:
        query = query.filter(
            Order.created_at >= datetime.combine(
                start_date, datetime.min.time()
            )
        )

    if end_date:
        query = query.filter(
            Order.created_at < datetime.combine(
                end_date + timedelta(days=1),
                datetime.min.time()
            )
        )

    orders = query.all()

    total_orders = len(orders)

    online_orders = [
        order for order in orders
        if order.channel == "online_store"
    ]

    cafe_orders = [
        order for order in orders
        if order.channel == "cafe"
    ]

    total_revenue = sum(
        float(order.total) for order in orders
    )

    online_revenue = sum(
        float(order.total)
        for order in orders
        if order.channel == "online_store"
    )

    cafe_revenue = sum(
        float(order.total)
        for order in orders
        if order.channel == "cafe"
    )

    average_order_value = (
        total_revenue / total_orders
        if total_orders > 0 else 0
    )

    online_aov = (
        online_revenue / len(online_orders)
        if online_orders else 0
    )

    cafe_aov = (
        cafe_revenue / len(cafe_orders)
        if cafe_orders else 0
    )

    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "online_revenue": round(online_revenue, 2),
        "cafe_revenue": round(cafe_revenue, 2),
        "average_order_value": round(average_order_value, 2),
        "online_orders": len(online_orders),
        "cafe_orders": len(cafe_orders),
        "online_aov": round(online_aov, 2),
        "cafe_aov": round(cafe_aov, 2)
    }


@app.get("/analytics/product-performance")
def product_performance(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db)
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date"
        )

    query = (
        db.query(OrderItem)
        .join(Order)
        .filter(Order.status != "cancelled")
    )

    if start_date:
        query = query.filter(
            Order.created_at >= datetime.combine(
                start_date, datetime.min.time()
            )
        )

    if end_date:
        query = query.filter(
            Order.created_at < datetime.combine(
                end_date + timedelta(days=1),
                datetime.min.time()
            )
        )

    order_items = query.all()

    store_sales = {}
    cafe_sales = {}

    for item in order_items:

        if item.store_product_id is not None:
            product = item.store_product
            sales = store_sales
            product_id = item.store_product_id

        else:
            product = item.cafe_menu_item
            sales = cafe_sales
            product_id = item.cafe_menu_item_id

        if product_id not in sales:
            sales[product_id] = {
                "product_id": product_id,
                "product_name": product.name,
                "quantity_sold": 0,
                "revenue": 0
            }

        sales[product_id]["quantity_sold"] += item.quantity

        sales[product_id]["revenue"] += (
            float(item.unit_price) * item.quantity
        )

    store_products = sorted(
        store_sales.values(),
        key=lambda x: x["quantity_sold"],
        reverse=True
    )

    cafe_products = sorted(
        cafe_sales.values(),
        key=lambda x: x["quantity_sold"],
        reverse=True
    )

    for product in store_products + cafe_products:
        product["revenue"] = round(product["revenue"], 2)

    return {
        "store_products": store_products,
        "cafe_menu_items": cafe_products
    }
@app.get("/analytics/customer-insights")
def customer_insights(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db)
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date"
        )

    query = (
        db.query(Order)
        .filter(Order.status != "cancelled")
    )

    if start_date:
        query = query.filter(
            Order.created_at >= datetime.combine(
                start_date, datetime.min.time()
            )
        )

    if end_date:
        query = query.filter(
            Order.created_at < datetime.combine(
                end_date + timedelta(days=1),
                datetime.min.time()
            )
        )

    orders = query.order_by(Order.created_at.asc()).all()

    customers = {}

    unlinked_guest_orders = 0
    for order in orders:

        if order.customer_id:
            customer_key = f"id_{order.customer_id}"

        elif order.phone:
            customer_key = f"phone_{order.phone.strip()}"

        else:
            unlinked_guest_orders += 1
            continue

        if customer_key not in customers:
            customers[customer_key] = {
                "customer_name": order.guest_name,
                "total_orders": 0,
                "total_spent": 0,
                "first_order": order.created_at
            }

        customer = customers[customer_key]

        customer["total_orders"] += 1
        customer["total_spent"] += float(order.total)

    total_customers = len(customers)

    new_customers = sum(
        1 for customer in customers.values()
        if customer["total_orders"] == 1
    )

    returning_customers = sum(
        1 for customer in customers.values()
        if customer["total_orders"] > 1
    )

    total_customer_orders = sum(
        customer["total_orders"]
        for customer in customers.values()
    )

    total_customer_spending = sum(
        customer["total_spent"]
        for customer in customers.values()
    )

    average_purchase_frequency = (
        total_customer_orders / total_customers
        if total_customers else 0
    )

    average_customer_spending = (
        total_customer_spending / total_customers
        if total_customers else 0
    )

    return {
        "total_identifiable_customers": total_customers,
        "new_customers": new_customers,
        "returning_customers": returning_customers,
        "unlinked_guest_orders": unlinked_guest_orders,
        "average_purchase_frequency": round(
            average_purchase_frequency, 2
        ),
        "average_customer_spending": round(
            average_customer_spending, 2
        )
    }
@app.get("/analytics/sales-trends")
def sales_trends(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db)
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date"
        )

    query = db.query(Order).filter(Order.status != "cancelled")
    if start_date:
        query = query.filter(
            Order.created_at >= datetime.combine(
                start_date, datetime.min.time()
            )
        )

    if end_date:
        query = query.filter(
            Order.created_at < datetime.combine(
                end_date + timedelta(days=1),
                datetime.min.time()
            )
        )

    orders = query.order_by(Order.created_at.asc()).all()

    daily_sales = {}

    for order in orders:
        date = order.created_at.strftime("%Y-%m-%d")

        if date not in daily_sales:
            daily_sales[date] = {
                "date": date,
                "total_orders": 0,
                "total_revenue": 0,
                "online_revenue": 0,
                "cafe_revenue": 0
            }

        daily_sales[date]["total_orders"] += 1
        daily_sales[date]["total_revenue"] += float(order.total)

        if order.channel == "online_store":
            daily_sales[date]["online_revenue"] += float(order.total)

        elif order.channel == "cafe":
            daily_sales[date]["cafe_revenue"] += float(order.total)

    results = list(daily_sales.values())

    for day in results:
        day["total_revenue"] = round(day["total_revenue"], 2)
        day["online_revenue"] = round(day["online_revenue"], 2)
        day["cafe_revenue"] = round(day["cafe_revenue"], 2)

    return {
        "daily_sales": results
    }
@app.get("/analytics/peak-hours")

def peak_hours(db: Session = Depends(get_db)):

    orders = (
        db.query(Order)
        .filter(Order.status != "cancelled")
        .all()
    )

    hourly_data = {}

    for hour in range(24):
        hourly_data[hour] = {
            "hour": hour,
            "total_orders": 0,
            "total_revenue": 0,
            "online_orders": 0,
            "cafe_orders": 0
        }

    for order in orders:
        hour = order.created_at.hour

        hourly_data[hour]["total_orders"] += 1
        hourly_data[hour]["total_revenue"] += float(order.total)

        if order.channel == "online_store":
            hourly_data[hour]["online_orders"] += 1

        elif order.channel == "cafe":
            hourly_data[hour]["cafe_orders"] += 1

    results = list(hourly_data.values())

    for item in results:
        item["total_revenue"] = round(item["total_revenue"], 2)

    peak_hour = max(
        results,
        key=lambda item: item["total_orders"]
    )

    return {
        "hourly_data": results,
        "peak_hour": peak_hour
    }
@app.get("/analytics/cafe-fulfilment")
def cafe_fulfilment_analytics(db: Session = Depends(get_db)):

    orders = (
        db.query(Order)
        .filter(Order.channel == "cafe")
        .filter(Order.status != "cancelled")
        .all()
    )

    fulfilment_data = {
        "dine_in": {
            "total_orders": 0,
            "total_revenue": 0
        },
        "takeaway": {
            "total_orders": 0,
            "total_revenue": 0
        }
    }

    for order in orders:
        fulfilment_type = order.fulfilment_type

        if fulfilment_type in fulfilment_data:
            fulfilment_data[fulfilment_type]["total_orders"] += 1
            fulfilment_data[fulfilment_type]["total_revenue"] += float(order.total)

    for data in fulfilment_data.values():
        data["total_revenue"] = round(data["total_revenue"], 2)
        data["average_order_value"] = (
            round(data["total_revenue"] / data["total_orders"], 2)
            if data["total_orders"] > 0 else 0
        )

    return fulfilment_data