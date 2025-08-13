import os
import json
import sqlite3
from datetime import datetime

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
PRODUCTS1_PATH = os.path.join(DATA_DIR, 'products1.json')
PRODUCTS0_PATH = os.path.join(DATA_DIR, 'products.json')
DB_PATH = os.path.join(DATA_DIR, 'products.db')

# Sizes to support
SIZES = ["S", "M", "L", "XL", "XXL","50ml","100ml"]

# Load product data
def load_products():
    if os.path.exists(PRODUCTS1_PATH):
        with open(PRODUCTS1_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    elif os.path.exists(PRODUCTS0_PATH):
        with open(PRODUCTS0_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        raise FileNotFoundError('No product data found!')

def create_tables(conn):
    c = conn.cursor()
    # Products table with all new fields
    c.execute(f'''
        CREATE TABLE IF NOT EXISTS products (
            sku TEXT PRIMARY KEY,
            name TEXT,
            title TEXT,
            category TEXT,
            subcategory TEXT,
            price REAL,
            originalPrice REAL,
            discount REAL,
            currency TEXT,
            description TEXT,
            tags TEXT,
            colors TEXT,
            material TEXT,
            brand TEXT,
            occasion TEXT,
            sleeveType TEXT,
            neckline TEXT,
            fit TEXT,
            embellishment TEXT,
            rating REAL,
            reviewCount INTEGER,
            productUrl TEXT,
            imageUrl TEXT,
            image TEXT,
            inStock BOOLEAN,
            size_in_length_m REAL,
            {' ,'.join([f'"{size}" BOOLEAN' for size in SIZES])}
        )
    ''')
    
    # --- Orders table (used in checkout API) ---
    c.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            name TEXT,
            address TEXT,
            phone TEXT,
            city TEXT,
            postal_code TEXT,
            payment_method TEXT,
            cart_items TEXT,
            total_amount REAL,
            status TEXT,
            created_at TEXT
        )
    ''')
    # Transactions table
    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            address TEXT,
            phone TEXT,
            payment_method TEXT,
            city TEXT,
            postal_code TEXT,
            skus TEXT,
            timestamp TEXT
        )
    ''')
    conn.commit()


def insert_products(conn, products):
    c = conn.cursor()
    for p in products:
        sku = p.get('SKU') or p.get('sku')
        if not sku:
            continue  # skip products without SKU
        
        # Prepare sizes as booleans
        sizes = set([s.upper() if s.isalpha() else s for s in p.get('sizes', [])] )
        print("sizes: ",sizes)
        size_bools = [s in sizes for s in SIZES]
        print("size_bools: ",size_bools)
        
        # Prepare list fields as comma-separated strings
        tags = ','.join(p.get('tags', []))
        colors = ','.join(p.get('colors', []))
        material = ','.join(p.get('material', []))
        occasion = ','.join(p.get('occasion', [])) if p.get('occasion') else None
        embellishment = ','.join(p.get('embellishment', [])) if p.get('embellishment') else None
        imageUrl = ','.join(p.get('imageUrl', [])) if p.get('imageUrl') else None
        
        subcategory = p.get('subCategory')
        size_in_length_m = p.get('sizes')[0] if subcategory and subcategory.lower() == 'unstitched suit' else None
        
        # Insert with all new fields
        quoted_sizes = ', '.join([f'"{size}"' for size in SIZES])

        c.execute(f'''
            INSERT OR REPLACE INTO products (
                sku, name, title, category, subcategory, price, originalPrice, discount, 
                currency, description, tags, colors, material, brand, occasion, 
                sleeveType, neckline, fit, embellishment, rating, reviewCount, 
                productUrl, imageUrl, image, inStock, size_in_length_m, {quoted_sizes}
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, {', '.join(['?']*len(SIZES))})
        ''', (
            sku,
            p.get('name') or p.get('title'),
            p.get('title'),
            p.get('category'),
            subcategory,
            p.get('price'),
            p.get('originalPrice'),
            p.get('discount'),
            p.get('currency'),
            p.get('description'),
            tags,
            colors,
            material,
            p.get('brand'),
            occasion,
            p.get('sleeveType'),
            p.get('neckline'),
            p.get('fit'),
            embellishment,
            p.get('rating'),
            p.get('reviewCount'),
            p.get('productUrl'),
            imageUrl,
            p.get('image'),
            bool(p.get('inStock', True)),
            size_in_length_m,
            *size_bools
        ))
    conn.commit()


def main():
    print('Loading products...')
    products = load_products()
    print(f'Loaded {len(products)} products.')
    print(f'Creating SQLite DB at {DB_PATH}...')
    conn = sqlite3.connect(DB_PATH)
    create_tables(conn)
    print('Populating products table...')
    insert_products(conn, products)
    print('Done!')
    conn.close()

if __name__ == '__main__':
    main() 