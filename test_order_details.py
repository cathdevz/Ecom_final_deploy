#!/usr/bin/env python
"""Test the fetch_buyer_order_details function with real data"""

import sys
import os
sys.path.insert(0, os.getcwd())

from app import fetch_buyer_order_details
from super_admin import get_supabase_client

print("[TEST] Testing fetch_buyer_order_details with real data...")

# Connect to Supabase
client = get_supabase_client()
if not client:
    print("[ERROR] Could not connect to Supabase")
    sys.exit(1)

# Get a test order
response = client.table('customer_orders').select('id, buyer_id, order_no, status').limit(1).execute()
if not hasattr(response, 'data') or not response.data:
    print("[ERROR] No orders found in database")
    sys.exit(1)

test_order = response.data[0]
buyer_id = test_order['buyer_id']
order_id = test_order['id']
order_no = test_order['order_no']

print(f"[TEST] Found test order: Order No={order_no}, buyer_id={buyer_id}, order_id={order_id}")
print(f"[TEST] Calling fetch_buyer_order_details({buyer_id}, {order_id})...")

# Call the function
result = fetch_buyer_order_details(buyer_id, order_id)

if result is None:
    print("[ERROR] Function returned None")
    sys.exit(1)

print(f"[SUCCESS] Function returned data!")
print(f"  - Order No: {result.get('order_no')}")
print(f"  - Status: {result.get('status')}")
print(f"  - Total: {result.get('total')}")
print(f"  - Items count: {len(result.get('items', []))}")

if result.get('items'):
    item = result['items'][0]
    print(f"  - First item: {item.get('product_name')} (Qty: {item.get('qty')})")

print("\n[SUCCESS] Function is working correctly!")
