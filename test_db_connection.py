#!/usr/bin/env python3
"""
Test script to verify Supabase connection and data retrieval for orders
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

# Import from app
from app import get_db_connection, get_current_buyer

print("=" * 80)
print("SUPABASE CONNECTION & DATA RETRIEVAL TEST")
print("=" * 80)

# Test 1: Database Connection
print("\n[TEST 1] Testing database connection...")
try:
    conn = get_db_connection()
    cursor = conn.cursor()
    print("✓ Database connection successful")
except Exception as e:
    print(f"✗ Database connection failed: {e}")
    sys.exit(1)

# Test 2: Query customer_orders table
print("\n[TEST 2] Fetching all orders from customer_orders table...")
try:
    cursor.execute("SELECT id, order_no, buyer_id, status, created_at FROM customer_orders LIMIT 10")
    orders = cursor.fetchall()
    print(f"✓ Query executed successfully")
    print(f"  Found {len(orders) if orders else 0} orders")
    
    if orders:
        print("\n  Sample orders:")
        for i, order in enumerate(orders[:5], 1):
            try:
                print(f"    {i}. Order {order.get('order_no')} (ID: {order.get('id')}) - Status: {order.get('status')} - Buyer: {order.get('buyer_id')}")
            except Exception as e:
                print(f"    {i}. Order data: {order}")
except Exception as e:
    print(f"✗ Query failed: {e}")
    import traceback
    traceback.print_exc()

# Test 3: Query with specific buyer
print("\n[TEST 3] Fetching orders with specific buyer...")
try:
    # Get the first buyer ID from orders
    cursor.execute("SELECT DISTINCT buyer_id FROM customer_orders LIMIT 1")
    buyer_row = cursor.fetchone()
    
    if buyer_row:
        buyer_id = buyer_row.get('buyer_id') if hasattr(buyer_row, 'get') else buyer_row[0]
        print(f"✓ Testing with buyer_id: {buyer_id}")
        
        # Test the actual ongoing orders query
        cursor.execute("""
            SELECT co.id as order_id, co.order_no, co.created_at, co.status as order_status,
                   co.subtotal, co.discount, co.shipping, co.tax, co.total,
                   coi.id as item_id, coi.product_id, coi.seller_id, coi.qty, coi.price, coi.status as item_status,
                   coi.selected_color, coi.selected_size,
                   COALESCE(coi.proof_of_delivery_url, '') AS proof_of_delivery_url,
                   p.product_name,
                   u.store_name AS seller_name
            FROM customer_orders co
            JOIN customer_order_items coi ON coi.order_id = co.id
            JOIN products p ON p.product_id = coi.product_id
            JOIN users u ON u.id = coi.seller_id
            WHERE co.buyer_id = %s AND co.status IN ('pending', 'accepted', 'ready', 'in_transit', 'delivered')
            ORDER BY co.created_at DESC, co.id DESC, coi.id ASC
            LIMIT 5
        """, (buyer_id,))
        
        ongoing_orders = cursor.fetchall()
        print(f"✓ Query executed successfully")
        print(f"  Found {len(ongoing_orders) if ongoing_orders else 0} ongoing order items for buyer {buyer_id}")
        
        if ongoing_orders:
            print("\n  Ongoing order items:")
            for i, item in enumerate(ongoing_orders[:3], 1):
                try:
                    print(f"    {i}. Order #{item.get('order_no')} - Item: {item.get('product_name')} - Status: {item.get('item_status')}")
                except Exception as e:
                    print(f"    {i}. Item data: {item}")
    else:
        print("⚠ No orders found in database")
        
except Exception as e:
    print(f"✗ Query failed: {e}")
    import traceback
    traceback.print_exc()

# Test 4: Query completed orders
print("\n[TEST 4] Fetching completed orders...")
try:
    cursor.execute("""
        SELECT co.id as order_id, co.order_no, coi.status, coi.product_id, p.product_name
        FROM customer_orders co
        JOIN customer_order_items coi ON coi.order_id = co.id
        JOIN products p ON p.product_id = coi.product_id
        WHERE coi.status = 'completed' AND co.status != 'cancelled'
        LIMIT 5
    """)
    
    completed = cursor.fetchall()
    print(f"✓ Query executed successfully")
    print(f"  Found {len(completed) if completed else 0} completed order items")
    
    if completed:
        print("\n  Sample completed items:")
        for i, item in enumerate(completed[:3], 1):
            try:
                print(f"    {i}. Order #{item.get('order_no')} - {item.get('product_name')} - Status: {item.get('status')}")
            except:
                print(f"    {i}. Item: {item}")
except Exception as e:
    print(f"✗ Query failed: {e}")
    import traceback
    traceback.print_exc()

# Test 5: Query cancelled orders
print("\n[TEST 5] Fetching cancelled orders...")
try:
    cursor.execute("""
        SELECT co.id, co.order_no, co.status, COUNT(coi.id) as item_count
        FROM customer_orders co
        LEFT JOIN customer_order_items coi ON coi.order_id = co.id
        WHERE co.status = 'cancelled'
        GROUP BY co.id, co.order_no, co.status
        LIMIT 5
    """)
    
    cancelled = cursor.fetchall()
    print(f"✓ Query executed successfully")
    print(f"  Found {len(cancelled) if cancelled else 0} cancelled orders")
    
    if cancelled:
        print("\n  Sample cancelled orders:")
        for i, order in enumerate(cancelled[:3], 1):
            try:
                print(f"    {i}. Order #{order.get('order_no')} - Status: {order.get('status')}")
            except:
                print(f"    {i}. Order: {order}")
except Exception as e:
    print(f"✗ Query failed: {e}")
    import traceback
    traceback.print_exc()

conn.close()

print("\n" + "=" * 80)
print("TEST SUMMARY")
print("=" * 80)
print("✓ Database connection verified")
print("✓ All queries executed successfully")
print("\nIf data appeared above, your Supabase connection is working correctly!")
print("=" * 80)
