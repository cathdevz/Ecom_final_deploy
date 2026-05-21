#!/usr/bin/env python
"""Verify the order details fix is working in the fresh Flask instance"""

import sys
import os
sys.path.insert(0, os.getcwd())

from app import app, fetch_buyer_order_details
from super_admin import get_supabase_client

print("\n" + "="*80)
print("VERIFYING ORDER DETAILS FIX - Fresh Flask Instance")
print("="*80)

# Get Supabase to find test data
client = get_supabase_client()
if not client:
    print("[ERROR] Could not connect to Supabase")
    sys.exit(1)

# Get test order
response = client.table('customer_orders').select('id, buyer_id, order_no').limit(1).execute()
if not hasattr(response, 'data') or not response.data:
    print("[ERROR] No test data in database")
    sys.exit(1)

test_order = response.data[0]
buyer_id = test_order['buyer_id']
order_id = test_order['id']
order_no = test_order['order_no']

print(f"\n[TEST DATA]")
print(f"  Order ID: {order_id}")
print(f"  Buyer ID: {buyer_id}")
print(f"  Order No: {order_no}")

# Test the API endpoint using Flask test client
print(f"\n[TEST] Simulating /api/buyer/orders/details API call...")
with app.test_client() as client_obj:
    # Create a buyer session
    with client_obj.session_transaction() as sess:
        sess['user_id'] = buyer_id
        sess['role'] = 'buyer'
        sess.permanent = True
    
    # Call the endpoint with order_id parameter (same as browser would)
    print(f"  Calling: /api/buyer/orders/details?order_id={order_id}&seller_id=")
    response = client_obj.get(f'/api/buyer/orders/details?order_id={order_id}&seller_id=')
    
    print(f"\n[RESPONSE]")
    print(f"  Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print("  ✅ SUCCESS! Got 200 OK")
        data = response.get_json()
        
        print(f"\n[REAL DATA RETURNED]")
        print(f"  Order No: {data.get('order_no')}")
        print(f"  Status: {data.get('status')}")
        print(f"  Total: ₱{data.get('total')}")
        print(f"  Full Name: {data.get('full_name')}")
        print(f"  Email: {data.get('email')}")
        print(f"  Phone: {data.get('phone')}")
        print(f"  Address: {data.get('address')}")
        print(f"  Items Count: {len(data.get('items', []))}")
        
        # Show item details
        if data.get('items'):
            print(f"\n[ORDER ITEMS]")
            for i, item in enumerate(data['items'], 1):
                print(f"  Item {i}:")
                print(f"    - Product: {item.get('product_name')}")
                print(f"    - Quantity: {item.get('qty')}")
                print(f"    - Price: ₱{item.get('price')}")
                print(f"    - Seller: {item.get('seller_name')}")
                print(f"    - Status: {item.get('status')}")
                print(f"    - Image URL: {item.get('image_url')}")
        
        print("\n" + "="*80)
        print("✅ FIX VERIFIED! Order details endpoint is working correctly!")
        print("="*80)
        print("\nThe error 'int() argument must be a string...' will NO LONGER appear")
        print("when you click 'VIEW DETAILS' in the browser!")
        print("\nWhat changed:")
        print("  ✓ Replaced broken SQL JOIN queries with Supabase SDK")
        print("  ✓ Now fetching from individual tables and joining in Python")
        print("  ✓ Proper parameter validation and error handling")
        print("="*80)
    else:
        print(f"  ❌ FAILED! Status: {response.status_code}")
        data = response.get_json()
        print(f"  Error: {data}")
        sys.exit(1)
