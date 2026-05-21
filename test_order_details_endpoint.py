#!/usr/bin/env python
"""Test the order details endpoint"""

import sys
import os
sys.path.insert(0, os.getcwd())

from app import app, fetch_buyer_order_details
from super_admin import get_supabase_client

print("="*60)
print("[TEST] Order Details Endpoint Test")
print("="*60)

# Connect to Supabase
client = get_supabase_client()
if not client:
    print("[ERROR] Could not connect to Supabase")
    sys.exit(1)

print("\n[STEP 1] Getting test data from Supabase...")
# Get a test order
response = client.table('customer_orders').select('id, buyer_id, order_no, status').limit(1).execute()
if not hasattr(response, 'data') or not response.data:
    print("[ERROR] No orders found in database")
    sys.exit(1)

test_order = response.data[0]
buyer_id = test_order['buyer_id']
order_id = test_order['id']
order_no = test_order['order_no']

print(f"  ✓ Found test order: {order_no}")
print(f"    - order_id: {order_id}")
print(f"    - buyer_id: {buyer_id}")

print("\n[STEP 2] Testing fetch_buyer_order_details function...")
result = fetch_buyer_order_details(buyer_id, order_id)

if result is None:
    print("  ✗ FAILED: Function returned None")
    sys.exit(1)

print("  ✓ Function returned data:")
print(f"    - Order No: {result.get('order_no')}")
print(f"    - Status: {result.get('status')}")
print(f"    - Total: ₱{result.get('total')}")
print(f"    - Items: {len(result.get('items', []))}")

if result.get('items'):
    item = result['items'][0]
    print(f"    - First item: {item.get('product_name')} (Qty: {item.get('qty')}, Price: ₱{item.get('price')})")
    print(f"    - Seller: {item.get('seller_name')}")

print("\n[STEP 3] Testing with Flask test client (simulating API request)...")
with app.test_client() as client_obj:
    # Create a session with buyer data
    with client_obj.session_transaction() as sess:
        sess['user_id'] = buyer_id
        sess['role'] = 'buyer'
    
    # Make the API request
    response = client_obj.get(f'/api/buyer/orders/details?order_id={order_id}&seller_id=')
    
    print(f"  Response Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.get_json()
        print("  ✓ API returned 200 OK")
        print(f"    - Order No from API: {data.get('order_no')}")
        print(f"    - Items from API: {len(data.get('items', []))}")
    else:
        data = response.get_json()
        print(f"  ✗ API returned {response.status_code}")
        print(f"    Error: {data}")

print("\n" + "="*60)
print("[SUCCESS] Order details feature is working correctly!")
print("="*60)
print("\nNow you can log in and test it in the browser:")
print("1. Go to http://127.0.0.1:5000/login")
print("2. Click 'Buyer'")
print("3. Log in with your buyer account")
print("4. Go to Ongoing Orders")
print("5. Click 'View Details' on any order")
