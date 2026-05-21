#!/usr/bin/env python3
"""
Verification script to check order status distribution in Supabase
and test the updated queries
"""

import os
from supabase import create_client

# Load environment
from dotenv import load_dotenv
load_dotenv()

SUPABASE_URL = "https://lcifhdhhbdkuhqlnfkek.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxjaWZoZGhoYmRrdWhxbG5ma2VrIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzA4NzE1MTYsImV4cCI6MjA4NjQ0NzUxNn0.L-eFf2AQYrK90vzT3SjaQ_Npr5MVwHRAWJGZlWegOBc"

try:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    print("=" * 70)
    print("VERIFYING ORDER STATUS DISTRIBUTION")
    print("=" * 70)
    
    # Get all orders with their statuses
    print("\n1. Checking customer_orders table status distribution:")
    try:
        response = supabase.table('customer_orders').select('id, status, created_at').execute()
        orders = response.data if hasattr(response, 'data') else response
        
        status_count = {}
        for order in orders:
            status = order.get('status', 'unknown')
            status_count[status] = status_count.get(status, 0) + 1
        
        print(f"\n   Found {len(orders)} total orders")
        print("   Status distribution:")
        for status, count in sorted(status_count.items()):
            print(f"     - {status}: {count} orders")
    except Exception as e:
        print(f"   Error fetching orders: {e}")
    
    # Get first test buyer's orders
    print("\n2. Checking sample buyer's orders (using first buyer):")
    try:
        # Get a buyer with orders
        response = supabase.table('customer_orders').select('buyer_id', count='exact').limit(1).execute()
        if response.data and len(response.data) > 0:
            test_buyer_id = response.data[0].get('buyer_id')
            
            if test_buyer_id:
                print(f"   Test buyer_id: {test_buyer_id}")
                
                # Ongoing orders (with new query)
                response = supabase.table('customer_orders')\
                    .select('id, status')\
                    .eq('buyer_id', test_buyer_id)\
                    .in_('status', ['pending', 'accepted', 'ready', 'in_transit', 'delivered'])\
                    .execute()
                ongoing = response.data if hasattr(response, 'data') else response
                print(f"   Ongoing orders (pending|accepted|ready|in_transit|delivered): {len(ongoing)}")
                for order in ongoing:
                    print(f"     - Order {order['id']}: {order['status']}")
                
                # Completed orders
                response = supabase.table('customer_order_items')\
                    .select('order_id, status')\
                    .eq('status', 'completed')\
                    .execute()
                completed_items = response.data if hasattr(response, 'data') else response
                completed_orders = set(item['order_id'] for item in completed_items if item.get('order_id'))
                print(f"   Completed orders (item status = completed): {len(completed_orders)}")
                for oid in list(completed_orders)[:5]:
                    print(f"     - Order {oid}")
                
                # Cancelled orders
                response = supabase.table('customer_orders')\
                    .select('id, status')\
                    .eq('buyer_id', test_buyer_id)\
                    .eq('status', 'cancelled')\
                    .execute()
                cancelled = response.data if hasattr(response, 'data') else response
                print(f"   Cancelled orders (status = cancelled): {len(cancelled)}")
                for order in cancelled:
                    print(f"     - Order {order['id']}: {order['status']}")
    except Exception as e:
        print(f"   Error checking buyer orders: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print("✓ Ongoing orders should now include: pending, accepted, ready, in_transit, delivered")
    print("✓ Completed orders should show items with status = 'completed'")
    print("✓ Cancelled orders should show orders with status = 'cancelled'")
    print("=" * 70)

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
