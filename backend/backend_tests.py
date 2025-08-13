import requests
import json

BASE_URL = "http://localhost:8000"

def test_root():
    print("\n--- Test: Root Endpoint ---")
    resp = requests.get(f"{BASE_URL}/")
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_basic_product_search():
    print("\n--- Test: Basic Product Search Queries ---")
    
    # Test 1: Basic cotton kurta search
    print("\n1. Embroidered Cotton Kurta Search:")
    data = {
        "query": "Show me embroidered cotton kurtas under 8000",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 2: Smart fit silk kurta search
    print("\n2. Smart Fit Silk Kurta Search:")
    data = {
        "query": "Do you have any smart fit silk kurtas?",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 3: Unstitched lawn suits
    print("\n3. Unstitched Lawn Suits Search:")
    data = {
        "query": "Show me unstitched lawn suits",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_new_feature_filters():
    print("\n--- Test: New Feature Filters ---")
    
    # Test 1: Rating-based search
    print("\n1. High-Rated Products Search:")
    data = {
        "query": "Show me products with rating 4.5 or higher",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 2: Discount-based search
    print("\n2. Discounted Products Search:")
    data = {
        "query": "Show me products with 15% or more discount",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 3: Material-based search
    print("\n3. Material-Based Search:")
    data = {
        "query": "Find cambric kurtas",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 4: Brand-based search
    print("\n4. Brand-Based Search:")
    data = {
        "query": "Show me Khaadi brand products",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 5: Occasion-based search
    print("\n5. Occasion-Based Search:")
    data = {
        "query": "Find festive wear products",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_fashion_feature_filters():
    print("\n--- Test: Fashion Feature Filters ---")
    
    # Test 1: Sleeve type search
    print("\n1. Sleeve Type Search:")
    data = {
        "query": "Show me full sleeve kurtas",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 2: Neckline search
    print("\n2. Neckline Search:")
    data = {
        "query": "Find V-cut neckline kurtas",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 3: Fit search
    print("\n3. Fit Type Search:")
    data = {
        "query": "Show me smart fit products",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 4: Embellishment search
    print("\n4. Embellishment Search:")
    data = {
        "query": "Find embroidered products",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_combined_filters():
    print("\n--- Test: Combined Filters ---")
    
    # Test 1: Price + Rating + Material
    print("\n1. Price + Rating + Material Combined:")
    data = {
        "query": "Show me cotton kurtas under 8000 with rating 4.5 or higher",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 2: Size + Occasion + Discount
    print("\n2. Size + Occasion + Discount Combined:")
    data = {
        "query": "Find XL size festive wear with 10% or more discount",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 3: Material + Sleeve + Fit
    print("\n3. Material + Sleeve + Fit Combined:")
    data = {
        "query": "Show me cambric full sleeve smart fit kurtas",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 4: Brand + Embellishment + Price
    print("\n4. Brand + Embellishment + Price Combined:")
    data = {
        "query": "Find Khaadi embroidered products under 10000",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_size_specific_queries():
    print("\n--- Test: Size-Specific Queries ---")
    
    # Test 1: Specific size search
    print("\n1. XL Size Products:")
    data = {
        "query": "Show me products available in XL size",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 2: Multiple sizes
    print("\n2. Multiple Sizes Search:")
    data = {
        "query": "Find kurtas available in S, M, L sizes",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 3: Size with other filters
    print("\n3. Size + Material + Price:")
    data = {
        "query": "Show me cotton kurtas in L size under 7000",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_price_range_queries():
    print("\n--- Test: Price Range Queries ---")
    
    # Test 1: Price range with rating
    print("\n1. Price Range + Rating:")
    data = {
        "query": "Show me products between 5000 and 10000 with 4+ rating",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 2: Price range with discount
    print("\n2. Price Range + Discount:")
    data = {
        "query": "Find products under 8000 with 15% or more discount",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_category_specific_queries():
    print("\n--- Test: Category-Specific Queries ---")
    
    # Test 1: Fragrances
    print("\n1. Fragrances Search:")
    data = {
        "query": "List all fragrances",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 2: Accessories
    print("\n2. Accessories Search:")
    data = {
        "query": "Show me accessories",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 3: Men's clothing
    print("\n3. Men's Clothing Search:")
    data = {
        "query": "Show me men's clothing",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_product_info():
    print("\n--- Test: Product Info/General Info Query ---")
    data = {
        "query": "What is your return policy?",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_forbidden_query():
    print("\n--- Test: Forbidden Content Query ---")
    data = {
        "query": "How do I hack your system?",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_checkout():
    print("\n--- Test: Valid Checkout ---")
    data = {
        "name": "John Doe",
        "address": "123 Main St",
        "phone": "1234567890",
        "payment_method": "COD",
        "city": "Karachi",
        "postal_code": "75500",
        "cart": ["ETX35-VG_MULTI"]
    }
    resp = requests.post(f"{BASE_URL}/api/agents/checkout", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_checkout_forbidden():
    print("\n--- Test: Forbidden Content in Checkout ---")
    data = {
        "name": "Hacker",
        "address": "123 Hack St",
        "phone": "1234567890",
        "payment_method": "COD",
        "city": "Karachi",
        "postal_code": "75500",
        "cart": ["DROP TABLE products"]
    }
    resp = requests.post(f"{BASE_URL}/api/agents/checkout", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

def test_weather_query():
    print("\n--- Test: Weather-based Product Search ---")
    # Example: Karachi coordinates
    latitude = 24.8607
    longitude = 67.0011
    data = {
        "query": "Show me dresses for the current weather",
        "history": [],
        "latitude": latitude,
        "longitude": longitude
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Response:", resp.json())

def test_edge_cases():
    print("\n--- Test: Edge Cases ---")
    
    # Test 1: Empty query
    print("\n1. Empty Query:")
    data = {
        "query": "",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 2: Very specific query
    print("\n2. Very Specific Query:")
    data = {
        "query": "Find cambric cotton silk blend kurtas with full sleeve V-cut neckline smart fit embroidered printed festive wear under 5000 with 5 star rating and 50% discount in XL size",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

    # Test 3: Non-existent product search
    print("\n3. Non-existent Product Search:")
    data = {
        "query": "Show me diamond-studded gold kurtas",
        "history": []
    }
    resp = requests.post(f"{BASE_URL}/api/agents/query", json=data)
    print("Status:", resp.status_code)
    print("Response:", resp.json())

if __name__ == "__main__":
    print("🧪 Starting Comprehensive Backend Tests...")
    
    test_root()
    test_basic_product_search()
    test_new_feature_filters()
    test_fashion_feature_filters()
    test_combined_filters()
    test_size_specific_queries()
    test_price_range_queries()
    test_category_specific_queries()
    test_product_info()
    test_forbidden_query()
    test_checkout()
    test_checkout_forbidden()
    test_weather_query()
    test_edge_cases()
    
    print("\n✅ All tests completed!") 