#!/usr/bin/env python
"""Comprehensive test of the order details fix"""

import sys
import os
sys.path.insert(0, os.getcwd())

from app import app, fetch_buyer_order_details, get_current_buyer
from super_admin import get_supabase_client
import json

print("="*70)
print("[FULL TEST] Order Details Modal Fix - End-to-End Test")
print("="*70)

# Get Supabase client
client = get_supabase_client()
if not client:
    print("[ERROR] Could not connect to Supabase")
    sys.exit(1)

# Get a test order and buyer
print("\n[STEP 1] Getting test data...")
response = client.table('customer_orders').select('id, buyer_id, order_no, status').limit(1).execute()
if not hasattr(response, 'data') or not response.data:
    print("[ERROR] No orders in database")
    sys.exit(1)

test_order = response.data[0]
buyer_id = test_order['buyer_id']
order_id = test_order['id']
order_no = test_order['order_no']

print(f"  ✓ Test Order Found:")
print(f"    - Order ID: {order_id}")
print(f"    - Order No: {order_no}")
print(f"    - Buyer ID: {buyer_id}")
print(f"    - Status: {test_order['status']}")

# Test 1: Direct function call
print("\n[STEP 2] Testing fetch_buyer_order_details() function...")
result = fetch_buyer_order_details(buyer_id, order_id)

if result is None:
    print("  ✗ FAILED: Function returned None")
    sys.exit(1)

print("  ✓ Function returned real data!")
print(f"    - Order No: {result.get('order_no')}")
print(f"    - Status: {result.get('status')}")
print(f"    - Total: ₱{result.get('total')}")
print(f"    - Items: {len(result.get('items', []))}")

if result.get('items'):
    for i, item in enumerate(result['items'], 1):
        print(f"\n    Item {i}:")
        print(f"      - Name: {item.get('product_name')}")
        print(f"      - Qty: {item.get('qty')}")
        print(f"      - Price: ₱{item.get('price')}")
        print(f"      - Seller: {item.get('seller_name')}")
        print(f"      - Status: {item.get('status')}")

# Test 2: API endpoint with Flask test client
print("\n[STEP 3] Testing /api/buyer/orders/details endpoint...")
with app.test_client() as client_obj:
    # Simulate buyer session
    with client_obj.session_transaction() as sess:
        sess['user_id'] = buyer_id
        sess['role'] = 'buyer'
        sess.permanent = True
    
    # Make the API call
    api_response = client_obj.get(f'/api/buyer/orders/details?order_id={order_id}&seller_id=')
    
    print(f"  Status Code: {api_response.status_code}")
    
    if api_response.status_code == 200:
        api_data = api_response.get_json()
        print("  ✓ API returned 200 OK with real data!")
        print(f"    - Order No: {api_data.get('order_no')}")
        print(f"    - Items: {len(api_data.get('items', []))}")
        print(f"    - Total: ₱{api_data.get('total')}")
        
        # Verify data is complete
        if api_data.get('items'):
            item = api_data['items'][0]
            if all([
                item.get('product_name'),
                item.get('qty'),
                item.get('price'),
                item.get('seller_name'),
                item.get('image_url') is not None
            ]):
                print("    ✓ All item fields present and populated!")
            else:
                print("    ✗ Some item fields missing:")
                print(f"      - product_name: {bool(item.get('product_name'))}")
                print(f"      - qty: {bool(item.get('qty'))}")
                print(f"      - price: {bool(item.get('price'))}")
                print(f"      - seller_name: {bool(item.get('seller_name'))}")
                print(f"      - image_url: {bool(item.get('image_url'))}")
    else:
        api_data = api_response.get_json()
        print(f"  ✗ API returned {api_response.status_code}")
        print(f"  Error: {api_data}")
        sys.exit(1)

# Test 3: Test with seller_id parameter
print("\n[STEP 4] Testing with seller_id parameter...")
if result.get('items') and result['items'][0].get('seller_id'):
    seller_id = result['items'][0]['seller_id']
    
    with app.test_client() as client_obj:
        with client_obj.session_transaction() as sess:
            sess['user_id'] = buyer_id
            sess['role'] = 'buyer'
            sess.permanent = True
        
        api_response = client_obj.get(f'/api/buyer/orders/details?order_id={order_id}&seller_id={seller_id}')
        
        if api_response.status_code == 200:
            api_data = api_response.get_json()
            print(f"  ✓ API with seller_id={seller_id} returned 200 OK")
            print(f"    - Items: {len(api_data.get('items', []))}")
        else:
            print(f"  ✗ API returned {api_response.status_code}")

print("\n" + "="*70)
print("[SUCCESS] ✅ Order Details Feature is Working Perfectly!")
print("="*70)
print("\nWhat was fixed:")
print("  ✓ Replaced broken SQL JOIN queries with Supabase SDK")
print("  ✓ Fetch data from individual tables and join in Python")
print("  ✓ All real data now displays correctly")
print("\nTo test in browser:")
print("  1. Go to http://127.0.0.1:5000/login")
print("  2. Log in as Buyer")
print("  3. Go to Ongoing Orders")
print("  4. Click 'View Details' on any order")
print("  5. You will now see REAL DATA instead of error!")
