import sqlite3

conn = sqlite3.connect("kirana_inventory.db")
cursor = conn.cursor()

# Create table for catalog items
cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visual_label TEXT NOT NULL,
    item_name TEXT NOT NULL,
    expected_weight REAL NOT NULL,
    tolerance REAL NOT NULL,
    selling_price REAL NOT NULL,
    cost_price REAL NOT NULL,
    stock_qty INTEGER NOT NULL
)
""")

# Create table for transactions
cursor.execute("""
CREATE TABLE IF NOT EXISTS sales (
    sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name TEXT NOT NULL,
    sold_price REAL NOT NULL,
    profit REAL NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# Seed test products (e.g., Santoor variants)
cursor.execute("DELETE FROM products")
cursor.executemany("""
INSERT INTO products (visual_label, item_name, expected_weight, tolerance, selling_price, cost_price, stock_qty)
VALUES (?, ?, ?, ?, ?, ?, ?)
""", [
    ("santoor_soap", "Santoor Soap Rs 10 (45g)", 45.0, 4.0, 10.0, 8.5, 50),
    ("santoor_soap", "Santoor Soap Rs 20 (100g)", 100.0, 6.0, 20.0, 16.5, 30),
    ("parle_g", "Parle-G Rs 5 (55g)", 55.0, 5.0, 5.0, 4.2, 100),
    ("maggie", "Maggi 2-Min Rs 14 (70g)", 70.0, 5.0, 14.0, 12.0, 40)
])

conn.commit()
conn.close()
print("Database initialized with sample Kirana items.")