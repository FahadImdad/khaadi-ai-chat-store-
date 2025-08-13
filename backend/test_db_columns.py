import os
import sys
from dotenv import load_dotenv
from langchain_community.utilities import SQLDatabase

# Add the backend directory to the path
sys.path.append(os.path.dirname(__file__))

# Load environment variables
BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, 'data') if 'data' in os.listdir(BASE_DIR) else os.path.join(os.path.dirname(BASE_DIR), 'data')
DB_PATH = os.path.join(DATA_DIR, 'products.db')
dotenv_path = os.path.join(BASE_DIR, '.env') if os.path.exists(os.path.join(BASE_DIR, '.env')) else os.path.join(os.path.dirname(BASE_DIR), '.env')
load_dotenv(dotenv_path)

def test_db_columns():
    """Test function to debug database column structure"""
    print("=== Database Column Test ===")
    print(f"Database path: {DB_PATH}")
    print(f"Database exists: {os.path.exists(DB_PATH)}")
    
    try:
        # Initialize database connection
        db = SQLDatabase.from_uri(f"sqlite:///{DB_PATH}")
        print("✓ Database connection successful")
        
        # Test 1: Get column names using LIMIT 0
        print("\n--- Test 1: Column names with LIMIT 0 ---")
        columns_result = db.run("SELECT * FROM products LIMIT 0")
        print(f"Result type: {type(columns_result)}")
        print(f"Result: {repr(columns_result)}")
        
        # Test 2: Get actual column names from schema
        print("\n--- Test 2: Schema information ---")
        try:
            schema_info = db.get_table_info("products")
            print(f"Schema info type: {type(schema_info)}")
            print(f"Schema info: {schema_info}")
        except Exception as e:
            print(f"Error getting schema info: {e}")
        
        # Test 3: Get a sample row to see the structure
        print("\n--- Test 3: Sample row structure ---")
        sample_result = db.run("SELECT * FROM products LIMIT 1")
        print(f"Sample result type: {type(sample_result)}")
        print(f"Sample result: {repr(sample_result)}")
        
        # Test 4: Count total columns
        print("\n--- Test 4: Column count ---")
        count_result = db.run("SELECT COUNT(*) FROM products")
        print(f"Total products: {count_result}")
        
        # Test 5: Get column names using PRAGMA
        print("\n--- Test 5: PRAGMA table_info ---")
        pragma_result = db.run("PRAGMA table_info(products)")
        print(f"PRAGMA result type: {type(pragma_result)}")
        print(f"PRAGMA result: {repr(pragma_result)}")
        
        # Test 6: Test the specific SKU query
        print("\n--- Test 6: Specific SKU query ---")
        sku_result = db.run("SELECT * FROM products WHERE sku = '25-06-6E2-09TA_MULTI'")
        print(f"SKU result type: {type(sku_result)}")
        print(f"SKU result: {repr(sku_result)}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_db_columns() 