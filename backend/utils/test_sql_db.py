import os
import sqlite3
import json
from dotenv import load_dotenv

# Load environment variables
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
DB_PATH = os.path.join(DATA_DIR, 'products.db')
PRODUCTS1_PATH = os.path.join(DATA_DIR, 'products1.json')
dotenv_path = os.path.join(BASE_DIR, '.env')
load_dotenv(dotenv_path)

def load_json_products():
    """Load products from JSON file for comparison"""
    if os.path.exists(PRODUCTS1_PATH):
        with open(PRODUCTS1_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def test_database_structure():
    """Test the database structure and show all columns"""
    print(f"Testing SQLite database at {DB_PATH}...")
    
    if not os.path.exists(DB_PATH):
        print("Database file not found!")
        return
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # Get table schema
    c.execute("PRAGMA table_info(products)")
    columns = c.fetchall()
    print("\nDatabase Schema:")
    print("=" * 50)
    for col in columns:
        print(f"{col['name']}: {col['type']}")
    
    # Count total products
    c.execute("SELECT COUNT(*) as count FROM products")
    count = c.fetchone()['count']
    print(f"\nTotal products in database: {count}")
    
    # Show sample products with new fields
    print("\nSample Products with New Fields:")
    print("=" * 50)
    c.execute("""
        SELECT sku, title, price, originalPrice, discount, brand, material, 
               sleeveType, neckline, fit, rating, reviewCount 
        FROM products 
        LIMIT 5
    """)
    products = c.fetchall()
    
    for product in products:
        print(f"\nSKU: {product['sku']}")
        print(f"Title: {product['title']}")
        print(f"Price: {product['price']} (Original: {product['originalPrice']}, Discount: {product['discount']}%)")
        print(f"Brand: {product['brand']}")
        print(f"Material: {product['material']}")
        print(f"Sleeve Type: {product['sleeveType']}")
        print(f"Neckline: {product['neckline']}")
        print(f"Fit: {product['fit']}")
        print(f"Rating: {product['rating']} ({product['reviewCount']} reviews)")
    
    conn.close()

def validate_sizes():
    """Validate that sizes are stored correctly by cross-checking with JSON"""
    print("\n\nValidating Size Storage:")
    print("=" * 50)
    
    # Load JSON data
    json_products = load_json_products()
    if not json_products:
        print("No JSON products found for comparison!")
        return
    
    # Create a mapping of SKU to sizes from JSON
    json_size_map = {}
    for product in json_products:
        sku = product.get('sku') or product.get('SKU')
        if sku:
            json_size_map[sku] = product.get('sizes', [])
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # Get all products with their size columns
    c.execute("""
        SELECT sku, title, S, M, L, XL, XXL 
        FROM products 
        ORDER BY sku
    """)
    db_products = c.fetchall()
    
    print(f"Validating {len(db_products)} products...")
    
    correct_count = 0
    incorrect_count = 0
    
    for db_product in db_products:
        sku = db_product['sku']
        json_sizes = json_size_map.get(sku, [])
        
        # Convert JSON sizes to expected boolean values
        expected_sizes = {
            'S': 'S' in json_sizes,
            'M': 'M' in json_sizes,
            'L': 'L' in json_sizes,
            'XL': 'XL' in json_sizes,
            'XXL': 'XXL' in json_sizes
        }
        
        # Get actual database values
        actual_sizes = {
            'S': bool(db_product['S']),
            'M': bool(db_product['M']),
            'L': bool(db_product['L']),
            'XL': bool(db_product['XL']),
            'XXL': bool(db_product['XXL'])
        }
        
        # Compare
        is_correct = expected_sizes == actual_sizes
        
        if is_correct:
            correct_count += 1
        else:
            incorrect_count += 1
            print(f"\n❌ Size mismatch for SKU: {sku}")
            print(f"  Title: {db_product['title']}")
            print(f"  JSON sizes: {json_sizes}")
            print(f"  Expected DB: {expected_sizes}")
            print(f"  Actual DB:   {actual_sizes}")
    
    print(f"\nSize Validation Results:")
    print(f"  ✅ Correct: {correct_count}")
    print(f"  ❌ Incorrect: {incorrect_count}")
    print(f"  📊 Accuracy: {correct_count/(correct_count+incorrect_count)*100:.1f}%")
    
    conn.close()

def test_size_queries():
    """Test various size-based queries"""
    print("\n\nTesting Size-Based Queries:")
    print("=" * 50)
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # Test 1: Products available in S
    print("\n1. Products available in S:")
    c.execute("""
        SELECT title, price, material 
        FROM products 
        WHERE S = 1 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['material']} - {row['price']}")
    
    # Test 2: Products available in M
    print("\n2. Products available in M:")
    c.execute("""
        SELECT title, price, material 
        FROM products 
        WHERE M = 1 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['material']} - {row['price']}")
    
    # Test 3: Products available in L
    print("\n3. Products available in L:")
    c.execute("""
        SELECT title, price, material 
        FROM products 
        WHERE L = 1 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['material']} - {row['price']}")
    
    # Test 4: Products available in XL
    print("\n4. Products available in XL:")
    c.execute("""
        SELECT title, price, material 
        FROM products 
        WHERE XL = 1 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['material']} - {row['price']}")
    
    # Test 5: Products available in XXL
    print("\n5. Products available in XXL:")
    c.execute("""
        SELECT title, price, material 
        FROM products 
        WHERE XXL = 1 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['material']} - {row['price']}")
    
    # Test 6: Products with multiple sizes
    print("\n6. Products with 3 or more sizes:")
    c.execute("""
        SELECT title, price, 
               (S + M + L + XL + XXL) as size_count
        FROM products 
        WHERE (S + M + L + XL + XXL) >= 3
        ORDER BY size_count DESC
        LIMIT 5
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['size_count']} sizes - {row['price']}")
    
    conn.close()

def test_queries():
    """Test various queries with new fields"""
    print("\n\nTesting Queries with New Fields:")
    print("=" * 50)
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # Test 1: Products with discount
    print("\n1. Products with discount > 10%:")
    c.execute("""
        SELECT title, price, originalPrice, discount 
        FROM products 
        WHERE discount > 10 
        ORDER BY discount DESC 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['price']} (was {row['originalPrice']}, {row['discount']}% off)")
    
    # Test 2: Products by material
    print("\n2. Cotton products:")
    c.execute("""
        SELECT title, material, price 
        FROM products 
        WHERE material LIKE '%Cotton%' 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['material']} - {row['price']}")
    
    # Test 3: Products by brand and rating
    print("\n3. High-rated Khaadi products:")
    c.execute("""
        SELECT title, rating, reviewCount, price 
        FROM products 
        WHERE brand = 'Khaadi' AND rating >= 4.5 
        ORDER BY rating DESC 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['rating']}★ ({row['reviewCount']} reviews) - {row['price']}")
    
    # Test 4: Products by occasion
    print("\n4. Festive wear products:")
    c.execute("""
        SELECT title, occasion, price, material 
        FROM products 
        WHERE occasion LIKE '%Festive%' 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['occasion']} - {row['material']} - {row['price']}")
    
    # Test 5: Products by sleeve type
    print("\n5. Full sleeve products:")
    c.execute("""
        SELECT title, sleeveType, price, material 
        FROM products 
        WHERE sleeveType = 'Full Sleeve' 
        LIMIT 3
    """)
    results = c.fetchall()
    for row in results:
        print(f"  {row['title']}: {row['sleeveType']} - {row['material']} - {row['price']}")
    
    conn.close()

def test_basic_database_queries():
    """Test basic database queries to verify data is accessible"""
    print("\n\nTesting Basic Database Queries:")
    print("=" * 50)
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # Test 1: Count all products
    print("\n1. Total Products Count:")
    c.execute("SELECT COUNT(*) as count FROM products")
    count = c.fetchone()['count']
    print(f"  Total products: {count}")
    
    # Test 2: Sample products with basic info
    print("\n2. Sample Products:")
    c.execute("""
        SELECT sku, title, price, rating, discount, material 
        FROM products 
        LIMIT 3
    """)
    products = c.fetchall()
    for product in products:
        print(f"  {product['title']}: {product['price']} PKR, Rating: {product['rating']}, Discount: {product['discount']}%, Material: {product['material']}")
    
    # Test 3: Test simple filters
    print("\n3. Simple Filter Tests:")
    
    # Test rating filter
    c.execute("SELECT COUNT(*) as count FROM products WHERE rating >= 4.5")
    high_rated = c.fetchone()['count']
    print(f"  Products with 4.5+ rating: {high_rated}")
    
    # Test discount filter
    c.execute("SELECT COUNT(*) as count FROM products WHERE discount >= 10")
    discounted = c.fetchone()['count']
    print(f"  Products with 10%+ discount: {discounted}")
    
    # Test material filter
    c.execute("SELECT COUNT(*) as count FROM products WHERE material LIKE '%Cotton%'")
    cotton = c.fetchone()['count']
    print(f"  Cotton products: {cotton}")
    
    # Test size filter
    c.execute("SELECT COUNT(*) as count FROM products WHERE XL = 1")
    xl_size = c.fetchone()['count']
    print(f"  Products in XL size: {xl_size}")
    
    conn.close()

def main():
    test_database_structure()
    test_basic_database_queries()
    validate_sizes()
    test_size_queries()
    test_queries()

if __name__ == '__main__':
    main() 