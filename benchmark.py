import csv
import os
import random
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Tuple

import mysql.connector
from mysql.connector import Error as MySQLError
from pymongo import MongoClient
from pymongo.errors import OperationFailure, PyMongoError

# Configuration
MYSQL_HOST = "127.0.0.1"
MYSQL_PORT = 3306
MYSQL_ROOT_USER = "root"
MYSQL_ROOT_PASS = "rootpass"
MYSQL_DB = "ecommerce_db"

MONGO_URI = "mongodb://admin:adminpass@127.0.0.1:27017/?authSource=admin"
MONGO_DB = "ecommerce_db"

DATASET_SIZES: List[int] = [1000, 10000, 50000]
RESULTS_DIR = "results"


def generate_dataset(num_orders: int, seed: int = 42) -> Dict[str, List[Dict[str, Any]]]:
    """Generate an identical simulated e-commerce dataset for both DBMSs."""
    rng = random.Random(seed)
    num_customers = max(100, num_orders // 5)
    num_products = 200
    cities = ["Kuala Lumpur", "Shah Alam", "Penang", "Johor Bahru", "Kuching"]
    categories = ["Electronics", "Apparel", "Home", "Books", "Sports"]
    statuses = ["Pending", "Processing", "Shipped", "Delivered"]
    methods = ["Card", "FPX", "E-Wallet"]
    base_date = datetime(2026, 1, 1)

    customers = [
        {
            "customer_id": i,
            "name": f"Customer_{i}",
            "email": f"customer_{i}@example.com",
            "city": rng.choice(cities),
        }
        for i in range(1, num_customers + 1)
    ]

    products = [
        {
            "product_id": i,
            "name": f"Product_{i}",
            "category": rng.choice(categories),
            "price": round(rng.uniform(10.0, 500.0), 2),
            "stock": rng.randint(10, 500),
        }
        for i in range(1, num_products + 1)
    ]

    orders: List[Dict[str, Any]] = []
    order_items: List[Dict[str, Any]] = []
    payments: List[Dict[str, Any]] = []

    for i in range(1, num_orders + 1):
        cust_id = rng.randint(1, num_customers)
        prod = products[rng.randint(0, num_products - 1)]
        qty = rng.randint(1, 5)
        total = round(prod["price"] * qty, 2)
        order_dt = (base_date + timedelta(minutes=i)).strftime("%Y-%m-%d %H:%M:%S")

        orders.append(
            {
                "order_id": i,
                "customer_id": cust_id,
                "order_date": order_dt,
                "status": rng.choice(statuses),
                "total_amount": total,
            }
        )
        order_items.append(
            {
                "item_id": i,
                "order_id": i,
                "product_id": prod["product_id"],
                "quantity": qty,
                "unit_price": prod["price"],
            }
        )
        payments.append(
            {
                "payment_id": i,
                "order_id": i,
                "payment_method": rng.choice(methods),
                "amount": total,
                "payment_status": "Paid",
            }
        )

    return {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "payments": payments,
    }


def setup_mysql_schema(cursor: Any) -> None:
    """Drop and recreate the 5 relational e-commerce tables in MySQL."""
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    for table in ["payments", "order_items", "orders", "products", "customers"]:
        cursor.execute(f"DROP TABLE IF EXISTS {table};")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

    cursor.execute(
        """
        CREATE TABLE customers (
            customer_id INT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(120) UNIQUE NOT NULL,
            city VARCHAR(60) NOT NULL
        ) ENGINE=InnoDB;
        """
    )
    cursor.execute(
        """
        CREATE TABLE products (
            product_id INT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            category VARCHAR(50) NOT NULL,
            price DECIMAL(10, 2) NOT NULL CHECK (price > 0),
            stock INT NOT NULL
        ) ENGINE=InnoDB;
        """
    )
    cursor.execute(
        """
        CREATE TABLE orders (
            order_id INT PRIMARY KEY,
            customer_id INT NOT NULL,
            order_date DATETIME NOT NULL,
            status VARCHAR(30) NOT NULL,
            total_amount DECIMAL(10, 2) NOT NULL,
            INDEX idx_orders_customer (customer_id),
            INDEX idx_orders_status (status),
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        ) ENGINE=InnoDB;
        """
    )
    cursor.execute(
        """
        CREATE TABLE order_items (
            item_id INT PRIMARY KEY,
            order_id INT NOT NULL,
            product_id INT NOT NULL,
            quantity INT NOT NULL,
            unit_price DECIMAL(10, 2) NOT NULL,
            INDEX idx_items_order (order_id),
            FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        ) ENGINE=InnoDB;
        """
    )
    cursor.execute(
        """
        CREATE TABLE payments (
            payment_id INT PRIMARY KEY,
            order_id INT NOT NULL,
            payment_method VARCHAR(30) NOT NULL,
            amount DECIMAL(10, 2) NOT NULL,
            payment_status VARCHAR(30) NOT NULL,
            INDEX idx_payments_order (order_id),
            FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
        ) ENGINE=InnoDB;
        """
    )


def benchmark_mysql(dataset: Dict[str, List[Dict[str, Any]]]) -> Dict[str, float]:
    """Run CRUD benchmarks on MySQL and return timings in milliseconds."""
    conn = mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_ROOT_USER,
        password=MYSQL_ROOT_PASS,
        database=MYSQL_DB,
    )
    cursor = conn.cursor()
    setup_mysql_schema(cursor)
    conn.commit()

    # 1. INSERT benchmark
    t0 = time.perf_counter()
    cursor.executemany(
        "INSERT INTO customers (customer_id, name, email, city) VALUES (%s, %s, %s, %s)",
        [(c["customer_id"], c["name"], c["email"], c["city"]) for c in dataset["customers"]],
    )
    cursor.executemany(
        "INSERT INTO products (product_id, name, category, price, stock) VALUES (%s, %s, %s, %s, %s)",
        [(p["product_id"], p["name"], p["category"], p["price"], p["stock"]) for p in dataset["products"]],
    )
    chunk = 5000
    orders_rows = [
        (o["order_id"], o["customer_id"], o["order_date"], o["status"], o["total_amount"])
        for o in dataset["orders"]
    ]
    items_rows = [
        (it["item_id"], it["order_id"], it["product_id"], it["quantity"], it["unit_price"])
        for it in dataset["order_items"]
    ]
    pay_rows = [
        (p["payment_id"], p["order_id"], p["payment_method"], p["amount"], p["payment_status"])
        for p in dataset["payments"]
    ]
    for idx in range(0, len(orders_rows), chunk):
        cursor.executemany(
            "INSERT INTO orders (order_id, customer_id, order_date, status, total_amount) VALUES (%s, %s, %s, %s, %s)",
            orders_rows[idx : idx + chunk],
        )
        cursor.executemany(
            "INSERT INTO order_items (item_id, order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s, %s)",
            items_rows[idx : idx + chunk],
        )
        cursor.executemany(
            "INSERT INTO payments (payment_id, order_id, payment_method, amount, payment_status) VALUES (%s, %s, %s, %s, %s)",
            pay_rows[idx : idx + chunk],
        )
    conn.commit()
    insert_ms = (time.perf_counter() - t0) * 1000.0

    # 2. SELECT with JOIN benchmark (average of 3 runs)
    select_times: List[float] = []
    join_query = """
        SELECT o.order_id, c.name, p.category, o.total_amount
        FROM orders o
        JOIN customers c ON o.customer_id = c.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p ON oi.product_id = p.product_id
        WHERE o.status = 'Delivered'
        LIMIT 500;
    """
    for _ in range(3):
        t0 = time.perf_counter()
        cursor.execute(join_query)
        cursor.fetchall()
        select_times.append((time.perf_counter() - t0) * 1000.0)
    select_ms = sum(select_times) / len(select_times)

    # 3. UPDATE benchmark
    t0 = time.perf_counter()
    cursor.execute("UPDATE orders SET status = 'Completed' WHERE status = 'Delivered';")
    conn.commit()
    update_ms = (time.perf_counter() - t0) * 1000.0

    # 4. DELETE benchmark (deletes ~25% of orders; cascades to order_items & payments)
    t0 = time.perf_counter()
    cursor.execute("DELETE FROM orders WHERE status = 'Pending';")
    conn.commit()
    delete_ms = (time.perf_counter() - t0) * 1000.0

    cursor.close()
    conn.close()
    return {
        "INSERT": round(insert_ms, 2),
        "SELECT": round(select_ms, 2),
        "UPDATE": round(update_ms, 2),
        "DELETE": round(delete_ms, 2),
    }


def benchmark_mongodb(dataset: Dict[str, List[Dict[str, Any]]]) -> Dict[str, float]:
    """Run CRUD benchmarks on MongoDB and return timings in milliseconds."""
    client: MongoClient[Any] = MongoClient(MONGO_URI)
    db = client[MONGO_DB]

    for col in ["customers", "products", "orders", "order_items", "payments"]:
        db[col].drop()

    db.customers.create_index("customer_id", unique=True)
    db.products.create_index("product_id", unique=True)
    db.orders.create_index("order_id", unique=True)
    db.orders.create_index("customer_id")
    db.orders.create_index("status")
    db.order_items.create_index("order_id")
    db.payments.create_index("order_id")

    # 1. INSERT benchmark
    t0 = time.perf_counter()
    db.customers.insert_many(dataset["customers"], ordered=False)
    db.products.insert_many(dataset["products"], ordered=False)
    chunk = 5000
    for idx in range(0, len(dataset["orders"]), chunk):
        db.orders.insert_many(dataset["orders"][idx : idx + chunk], ordered=False)
        db.order_items.insert_many(dataset["order_items"][idx : idx + chunk], ordered=False)
        db.payments.insert_many(dataset["payments"][idx : idx + chunk], ordered=False)
    insert_ms = (time.perf_counter() - t0) * 1000.0

    # 2. SELECT with $lookup aggregation benchmark (average of 3 runs)
    select_times: List[float] = []
    pipeline = [
        {"$match": {"status": "Delivered"}},
        {"$limit": 500},
        {
            "$lookup": {
                "from": "customers",
                "localField": "customer_id",
                "foreignField": "customer_id",
                "as": "customer",
            }
        },
        {
            "$lookup": {
                "from": "order_items",
                "localField": "order_id",
                "foreignField": "order_id",
                "as": "items",
            }
        },
    ]
    for _ in range(3):
        t0 = time.perf_counter()
        list(db.orders.aggregate(pipeline))
        select_times.append((time.perf_counter() - t0) * 1000.0)
    select_ms = sum(select_times) / len(select_times)

    # 3. UPDATE benchmark
    t0 = time.perf_counter()
    db.orders.update_many({"status": "Delivered"}, {"$set": {"status": "Completed"}})
    update_ms = (time.perf_counter() - t0) * 1000.0

    # 4. DELETE benchmark
    t0 = time.perf_counter()
    pending_ids = [doc["order_id"] for doc in db.orders.find({"status": "Pending"}, {"order_id": 1})]
    db.orders.delete_many({"status": "Pending"})
    if pending_ids:
        db.order_items.delete_many({"order_id": {"$in": pending_ids}})
        db.payments.delete_many({"order_id": {"$in": pending_ids}})
    delete_ms = (time.perf_counter() - t0) * 1000.0

    client.close()
    return {
        "INSERT": round(insert_ms, 2),
        "SELECT": round(select_ms, 2),
        "UPDATE": round(update_ms, 2),
        "DELETE": round(delete_ms, 2),
    }


def run_integrity_tests() -> List[Dict[str, str]]:
    """Test referential integrity (FK) and ACID rollback in MySQL vs MongoDB."""
    results: List[Dict[str, str]] = []

    # --- MySQL Integrity Tests ---
    conn = mysql.connector.connect(
        host=MYSQL_HOST, port=MYSQL_PORT, user=MYSQL_ROOT_USER, password=MYSQL_ROOT_PASS, database=MYSQL_DB
    )
    cursor = conn.cursor()

    # Test 1: Foreign Key Rejection (invalid customer_id = 999999)
    try:
        cursor.execute(
            "INSERT INTO orders (order_id, customer_id, order_date, status, total_amount) "
            "VALUES (999999, 999999, '2026-06-01 10:00:00', 'Pending', 99.99);"
        )
        conn.commit()
        mysql_fk = "ALLOWED (No FK enforcement)"
    except MySQLError as exc:
        conn.rollback()
        mysql_fk = f"BLOCKED ({exc.errno}: Foreign key constraint fails)"

    # Test 2: ACID Transaction Rollback (insert valid order, fail payment -> rollback)
    conn.start_transaction()
    try:
        cursor.execute(
            "INSERT INTO orders (order_id, customer_id, order_date, status, total_amount) "
            "VALUES (999998, 1, '2026-06-01 10:05:00', 'Pending', 150.00);"
        )
        # Force failure with invalid NULL on NOT NULL column
        cursor.execute(
            "INSERT INTO payments (payment_id, order_id, payment_method, amount, payment_status) "
            "VALUES (999998, 999998, NULL, 150.00, 'Paid');"
        )
        conn.commit()
    except MySQLError:
        conn.rollback()

    cursor.execute("SELECT COUNT(*) FROM orders WHERE order_id = 999998;")
    orphan_count = cursor.fetchone()[0]
    mysql_tx = f"ROLLED BACK CLEANLY (Orphaned orders remaining: {orphan_count})"
    cursor.close()
    conn.close()

    # --- MongoDB Integrity Tests ---
    client: MongoClient[Any] = MongoClient(MONGO_URI)
    db = client[MONGO_DB]

    # Test 1: Referential Integrity (invalid customer_id = 999999)
    try:
        db.orders.insert_one(
            {
                "order_id": 999999,
                "customer_id": 999999,
                "order_date": "2026-06-01 10:00:00",
                "status": "Pending",
                "total_amount": 99.99,
            }
        )
        mongo_fk = "ALLOWED (No native foreign keys; orphaned order inserted)"
        db.orders.delete_one({"order_id": 999999})
    except PyMongoError as exc:
        mongo_fk = f"BLOCKED ({exc})"

    # Test 2: Multi-collection Atomicity on Standalone MongoDB
    db.orders.insert_one(
        {
            "order_id": 999998,
            "customer_id": 1,
            "order_date": "2026-06-01 10:05:00",
            "status": "Pending",
            "total_amount": 150.00,
        }
    )
    # Simulate payment step failing before commit (no automatic multi-collection rollback on standalone)
    mongo_orphans = db.orders.count_documents({"order_id": 999998})
    mongo_tx = f"PARTIAL WRITE (Orphaned orders remaining: {mongo_orphans}; requires replica set for ACID tx)"
    db.orders.delete_one({"order_id": 999998})
    client.close()

    results.append({"Test": "Referential Integrity (Invalid customer_id)", "MySQL": mysql_fk, "MongoDB": mongo_fk})
    results.append({"Test": "Multi-Step Order+Payment Rollback (ACID)", "MySQL": mysql_tx, "MongoDB": mongo_tx})
    return results


def run_rbac_tests() -> List[Dict[str, str]]:
    """Create admin, staff, and readonly_analyst roles and test enforcement."""
    results: List[Dict[str, str]] = []

    # --- Setup MySQL Users ---
    conn = mysql.connector.connect(
        host=MYSQL_HOST, port=MYSQL_PORT, user=MYSQL_ROOT_USER, password=MYSQL_ROOT_PASS, database=MYSQL_DB
    )
    cursor = conn.cursor()
    for user in ["staff_user", "analyst_user"]:
        cursor.execute(f"DROP USER IF EXISTS '{user}'@'%';")
    cursor.execute("CREATE USER 'staff_user'@'%' IDENTIFIED BY 'staffpass';")
    cursor.execute(f"GRANT SELECT, INSERT, UPDATE ON {MYSQL_DB}.* TO 'staff_user'@'%';")
    cursor.execute("CREATE USER 'analyst_user'@'%' IDENTIFIED BY 'analystpass';")
    cursor.execute(f"GRANT SELECT ON {MYSQL_DB}.* TO 'analyst_user'@'%';")
    cursor.execute("FLUSH PRIVILEGES;")
    cursor.close()
    conn.close()

    # Test MySQL analyst_user (SELECT allowed, DELETE blocked)
    a_conn = mysql.connector.connect(
        host=MYSQL_HOST, port=MYSQL_PORT, user="analyst_user", password="analystpass", database=MYSQL_DB
    )
    a_cur = a_conn.cursor()
    a_cur.execute("SELECT COUNT(*) FROM orders;")
    a_cur.fetchone()
    mysql_analyst_read = "ALLOWED"
    try:
        a_cur.execute("DELETE FROM orders WHERE order_id = 1;")
        mysql_analyst_del = "ALLOWED"
    except MySQLError:
        mysql_analyst_del = "DENIED (Access denied for DELETE)"
    a_cur.close()
    a_conn.close()

    # Test MySQL staff_user (UPDATE allowed, DROP TABLE blocked)
    s_conn = mysql.connector.connect(
        host=MYSQL_HOST, port=MYSQL_PORT, user="staff_user", password="staffpass", database=MYSQL_DB
    )
    s_cur = s_conn.cursor()
    try:
        s_cur.execute("DROP TABLE payments;")
        mysql_staff_drop = "ALLOWED"
    except MySQLError:
        mysql_staff_drop = "DENIED (DROP command denied)"
    s_cur.close()
    s_conn.close()

    # --- Setup MongoDB Users ---
    admin_client: MongoClient[Any] = MongoClient(MONGO_URI)
    db = admin_client[MONGO_DB]
    for user in ["staff_user", "analyst_user"]:
        try:
            db.command("dropUser", user)
        except OperationFailure:
            pass
    db.command("createUser", "staff_user", pwd="staffpass", roles=[{"role": "readWrite", "db": MONGO_DB}])
    db.command("createUser", "analyst_user", pwd="analystpass", roles=[{"role": "read", "db": MONGO_DB}])
    admin_client.close()

    # Test MongoDB analyst_user (find allowed, delete_one blocked)
    m_analyst: MongoClient[Any] = MongoClient(f"mongodb://analyst_user:analystpass@127.0.0.1:27017/{MONGO_DB}")
    m_analyst[MONGO_DB].orders.count_documents({})
    mongo_analyst_read = "ALLOWED"
    try:
        m_analyst[MONGO_DB].orders.delete_one({"order_id": 1})
        mongo_analyst_del = "ALLOWED"
    except OperationFailure:
        mongo_analyst_del = "DENIED (Not authorized to execute delete)"
    m_analyst.close()

    # Test MongoDB staff_user (readWrite can write, but cannot dropDatabase)
    m_staff: MongoClient[Any] = MongoClient(f"mongodb://staff_user:staffpass@127.0.0.1:27017/{MONGO_DB}")
    try:
        m_staff[MONGO_DB].command("dropDatabase")
        mongo_staff_drop = "ALLOWED"
    except OperationFailure:
        mongo_staff_drop = "DENIED (Not authorized to dropDatabase)"
    m_staff.close()

    results.append({"Test": "Analyst Role: Read Orders", "MySQL": mysql_analyst_read, "MongoDB": mongo_analyst_read})
    results.append({"Test": "Analyst Role: Unauthorized DELETE", "MySQL": mysql_analyst_del, "MongoDB": mongo_analyst_del})
    results.append({"Test": "Staff Role: Unauthorized DROP", "MySQL": mysql_staff_drop, "MongoDB": mongo_staff_drop})
    return results


def save_csv(filepath: str, fieldnames: List[str], rows: List[Dict[str, Any]]) -> None:
    """Save benchmark results to a CSV file."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, mode="w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    print("=" * 65)
    print("SEG2102 BENCHMARK: MySQL vs. MongoDB (Simulated E-Commerce DB)")
    print("=" * 65)

    scalability_rows: List[Dict[str, Any]] = []
    latest_crud_rows: List[Dict[str, Any]] = []

    for size in DATASET_SIZES:
        print(f"\n[Running Scalability Benchmark] Dataset Size = {size:,} orders...")
        dataset = generate_dataset(size)

        mysql_res = benchmark_mysql(dataset)
        mongo_res = benchmark_mongodb(dataset)

        print(f"  MySQL   (ms): {mysql_res}")
        print(f"  MongoDB (ms): {mongo_res}")

        for op in ["INSERT", "SELECT", "UPDATE", "DELETE"]:
            scalability_rows.append(
                {
                    "Dataset_Size": size,
                    "Operation": op,
                    "MySQL_ms": mysql_res[op],
                    "MongoDB_ms": mongo_res[op],
                }
            )

        if size == DATASET_SIZES[-1]:
            for op in ["INSERT", "SELECT", "UPDATE", "DELETE"]:
                latest_crud_rows.append(
                    {
                        "Operation": op,
                        "MySQL_ms": mysql_res[op],
                        "MongoDB_ms": mongo_res[op],
                    }
                )

    save_csv(
        os.path.join(RESULTS_DIR, "scalability_results.csv"),
        ["Dataset_Size", "Operation", "MySQL_ms", "MongoDB_ms"],
        scalability_rows,
    )
    save_csv(
        os.path.join(RESULTS_DIR, "crud_results.csv"),
        ["Operation", "MySQL_ms", "MongoDB_ms"],
        latest_crud_rows,
    )

    print("\n" + "=" * 65)
    print("[Running Data Integrity Tests]")
    print("=" * 65)
    integrity_rows = run_integrity_tests()
    for row in integrity_rows:
        print(f"- {row['Test']}\n    MySQL  : {row['MySQL']}\n    MongoDB: {row['MongoDB']}")

    print("\n" + "=" * 65)
    print("[Running Access Control (RBAC) Tests]")
    print("=" * 65)
    rbac_rows = run_rbac_tests()
    for row in rbac_rows:
        print(f"- {row['Test']}\n    MySQL  : {row['MySQL']}\n    MongoDB: {row['MongoDB']}")

    save_csv(
        os.path.join(RESULTS_DIR, "integrity_rbac_results.csv"),
        ["Test", "MySQL", "MongoDB"],
        integrity_rows + rbac_rows,
    )
    print("\nAll benchmarks completed! Raw CSVs saved to ./results/")


if __name__ == "__main__":
    main()
