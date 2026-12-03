
import sqlite3
from pathlib import Path
from decimal import Decimal

from sqlalchemy import text

from database import SessionLocal
from models import (
    Customer,
    StoreProduct,
    Inventory,
    Order,
    OrderItem,
)

SQLITE_PATH = Path(__file__).resolve().parent / "slowbrew.db"

# Read the original SQLite records
source = sqlite3.connect(SQLITE_PATH)
source.row_factory = sqlite3.Row

try:
    customers = source.execute(
        "SELECT * FROM customers ORDER BY id"
    ).fetchall()

    products = source.execute(
        "SELECT * FROM products ORDER BY id"
    ).fetchall()

    orders = source.execute(
        "SELECT * FROM orders ORDER BY id"
    ).fetchall()

    items = source.execute(
        "SELECT * FROM order_items ORDER BY id"
    ).fetchall()

finally:
    source.close()


# Transfer everything in one PostgreSQL transaction
with SessionLocal.begin() as db:

    # Prevent accidental duplicate imports
    target_tables = [
        Customer,
        StoreProduct,
        Inventory,
        Order,
        OrderItem,
    ]

    for table in target_tables:
        if db.query(table).first():
            raise RuntimeError(
                f"{table.__tablename__} is not empty. "
                "Migration stopped to prevent duplicate data."
            )

    # 1. Customers
    for row in customers:
        db.add(Customer(
            id=row["id"],
            name=row["name"],
            email=row["email"],
        ))

    db.flush()

    # 2. Store products and their current stock
    for row in products:
        product = StoreProduct(
            id=row["id"],
            name=row["name"],
            category=row["category"],
            price=Decimal(str(row["price"])),
            is_active=True,
        )

        db.add(product)
        db.flush()

        db.add(Inventory(
            store_product_id=product.id,
            quantity_on_hand=row["stock"],
            low_stock_threshold=10,
        ))

    db.flush()

    # 3. Historical orders
    for row in orders:
        customer = db.get(Customer, row["customer_id"])

        db.add(Order(
            id=row["id"],
            customer_id=row["customer_id"],
            channel="online_store",
            fulfilment_type="delivery",
            guest_name=customer.name if customer else "Historical Customer",
            total=Decimal(str(row["total"])),
            status=row["status"],
        ))

    db.flush()

    # 4. Historical order items
    for row in items:
        db.add(OrderItem(
            id=row["id"],
            order_id=row["order_id"],
            store_product_id=row["product_id"],
            cafe_menu_item_id=None,
            quantity=row["quantity"],
            unit_price=Decimal(str(row["price"])),
        ))

    db.flush()

    # 5. Reset PostgreSQL ID sequences
    for table_name in [
        "customers",
        "store_products",
        "inventory",
        "orders",
        "order_items",
    ]:
        db.execute(text(
            f"""
            SELECT setval(
                pg_get_serial_sequence('{table_name}', 'id'),
                COALESCE((SELECT MAX(id) FROM {table_name}), 1),
                (SELECT MAX(id) IS NOT NULL FROM {table_name})
            )
            """
        ))

print("SQLite to PostgreSQL migration completed!")
print(f"Customers transferred: {len(customers)}")
print(f"Products transferred: {len(products)}")
print(f"Orders transferred: {len(orders)}")
print(f"Order items transferred: {len(items)}")
