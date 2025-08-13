import sqlite3
import os

def create_orders_table():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    db_path = os.path.join(base_dir, 'data', 'products.db')
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        order_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        address TEXT NOT NULL,
        phone TEXT NOT NULL,
        city TEXT,
        postal_code TEXT,
        payment_method TEXT NOT NULL,
        cart_items TEXT NOT NULL,  -- JSON string of SKUs
        total_amount REAL NOT NULL,
        status TEXT NOT NULL,
        created_at TIMESTAMP NOT NULL,
        card_details TEXT  -- JSON string of card details (optional)
    )
    ''')
    
    conn.commit()
    conn.close()
    print("Orders table created successfully!")

if __name__ == "__main__":
    create_orders_table()
