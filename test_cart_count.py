#!/usr/bin/env python
"""Quick test to verify cart count calculation."""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from app import _db_cart_count, get_db_connection

# Test with user_id = 1 (or whatever the logged-in user is)
test_user_id = 1

print(f"\n=== Testing Cart Count for User {test_user_id} ===\n")

# Get the count
count = _db_cart_count(test_user_id)
print(f"Cart count returned: {count}")

# Also manually query to verify
try:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get user's cart
    cursor.execute("SELECT cart_id FROM carts WHERE user_id=%s", (test_user_id,))
    cart_row = cursor.fetchone()
    if cart_row:
        cart_id = cart_row.get('cart_id') if hasattr(cart_row, 'get') else cart_row[0]
        print(f"User's cart_id: {cart_id}")
        
        # Query items
        cursor.execute("SELECT product_id, qty FROM cart_items WHERE cart_id=%s", (cart_id,))
        items = cursor.fetchall() or []
        print(f"\nCart items ({len(items)} rows):")
        total_qty = 0
        for item in items:
            product_id = item.get('product_id') if hasattr(item, 'get') else item[0]
            qty = item.get('qty') if hasattr(item, 'get') else item[1]
            print(f"  - Product {product_id}: qty={qty}")
            total_qty += int(qty or 0)
        print(f"\nTotal quantity sum: {total_qty}")
    else:
        print(f"No cart found for user {test_user_id}")
    
    conn.close()
except Exception as e:
    print(f"Error during verification: {e}")
    import traceback
    traceback.print_exc()

print(f"\n✓ Expected: cart count should equal sum of quantities")
print(f"✓ Actual: {count}\n")
