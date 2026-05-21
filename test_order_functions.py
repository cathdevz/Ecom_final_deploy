#!/usr/bin/env python3
"""
Quick test to verify the new order fetching functions work
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app import fetch_buyer_ongoing_orders, fetch_buyer_completed_orders, fetch_buyer_cancelled_orders, get_supabase_client

print("=" * 80)
print("TESTING NEW ORDER FETCHING FUNCTIONS")
print("=" * 80)

# Test Supabase connection
print("\n[TEST] Checking Supabase connection...")
client = get_supabase_client()
if client:
    print("✓ Supabase client available")
else:
    print("✗ Supabase client not available")
    sys.exit(1)

# Get a test buyer ID
print("\n[TEST] Getting test buyer...")
try:
    response = client.table('customer_orders').select('DISTINCT buyer_id').limit(1).execute()
    if hasattr(response, 'data') and response.data:
        test_buyer_id = response.data[0]['buyer_id']
        print(f"✓ Test buyer_id: {test_buyer_id}")
        
        # Test ongoing orders
        print(f"\n[TEST] Fetching ongoing orders for buyer {test_buyer_id}...")
        ongoing = fetch_buyer_ongoing_orders(test_buyer_id)
        print(f"✓ Ongoing orders: {len(ongoing)} orders")
        if ongoing:
            print(f"  First order: {ongoing[0].get('order_no')} - {len(ongoing[0].get('items', []))} items")
        
        # Test completed orders
        print(f"\n[TEST] Fetching completed orders...")
        completed = fetch_buyer_completed_orders(test_buyer_id)
        print(f"✓ Completed orders: {len(completed)} orders")
        if completed:
            print(f"  First order: {completed[0].get('order_no')} - {len(completed[0].get('items', []))} items")
        
        # Test cancelled orders
        print(f"\n[TEST] Fetching cancelled orders...")
        cancelled = fetch_buyer_cancelled_orders(test_buyer_id)
        print(f"✓ Cancelled orders: {len(cancelled)} orders")
        if cancelled:
            print(f"  First order: {cancelled[0].get('order_no')} - {len(cancelled[0].get('items', []))} items")
        
        print("\n" + "=" * 80)
        print("✓ ALL TESTS PASSED - Functions are working!")
        print("=" * 80)
    else:
        print("✗ No buyers found in database")
        sys.exit(1)
        
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
