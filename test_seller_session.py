#!/usr/bin/env python3
"""
Test script to simulate seller session and test the reviews API
"""
import requests
import json

BASE_URL = "http://127.0.0.1:5000"

def test_with_seller_session():
    """Test API endpoints with simulated seller session"""
    print("Testing Seller Reviews API with Simulated Session")
    print("=" * 60)
    
    # Create a session
    session = requests.Session()
    
    # Simulate seller login by setting session data
    # Note: This would normally be done through the login process
    login_data = {
        'email': 'mazeljoya.24@gmail.com',
        'password': 'MazeYellow60'
    }
    
    print("1. Attempting seller login...")
    login_response = session.post(f"{BASE_URL}/login", data=login_data)
    print(f"Login Status: {login_response.status_code}")
    
    if login_response.status_code == 200:
        print("✅ Login successful!")
        
        # Test the products endpoint
        print("\n2. Testing /api/seller/reviews/products...")
        products_response = session.get(f"{BASE_URL}/api/seller/reviews/products")
        print(f"Products API Status: {products_response.status_code}")
        
        if products_response.status_code == 200:
            data = products_response.json()
            print(f"✅ Products API Success!")
            print(f"Found {len(data.get('items', []))} products")
            
            if data.get('items'):
                print("\nFirst 3 products:")
                for i, item in enumerate(data['items'][:3]):
                    print(f"  {i+1}. {item.get('product_name')} - Rating: {item.get('avg_rating')} ({item.get('total_reviews')} reviews)")
                    
                # Test reviews for first product
                first_product_id = data['items'][0]['product_id']
                print(f"\n3. Testing reviews for product {first_product_id}...")
                reviews_response = session.get(f"{BASE_URL}/api/seller/reviews/list?product_id={first_product_id}")
                print(f"Reviews API Status: {reviews_response.status_code}")
                
                if reviews_response.status_code == 200:
                    reviews_data = reviews_response.json()
                    print(f"✅ Reviews API Success!")
                    print(f"Found {len(reviews_data.get('items', []))} reviews")
                    
                    if reviews_data.get('items'):
                        print("\nFirst 2 reviews:")
                        for i, review in enumerate(reviews_data['items'][:2]):
                            print(f"  {i+1}. Rating: {review.get('rating')}/5 - {review.get('buyer_name')}")
                            print(f"     Comment: {review.get('comment', 'No comment')}")
                else:
                    print(f"❌ Reviews API failed: {reviews_response.text}")
            else:
                print("❌ No products found for this seller")
        else:
            print(f"❌ Products API failed: {products_response.text}")
    else:
        print(f"❌ Login failed: {login_response.text}")

if __name__ == "__main__":
    test_with_seller_session()
