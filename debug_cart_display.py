#!/usr/bin/env python3
"""Debug script to check cart data consistency"""
import sys
sys.path.insert(0, r'c:\Users\arian\OneDrive\Desktop\final\ecom_final-webby-main')

from app import get_db_connection, _db_cart_count, _db_cart_items_full, get_supabase_client

def debug_cart():
    print("\n" + "="*70)
    print("CART DATA DEBUG")
    print("="*70)
    
    try:
        # Get all carts with items
        conn = get_db_connection()
        cursor = conn.cursor()
        
        print("\n1. CHECKING ALL CARTS WITH ITEMS:")
        cursor.execute("""
            SELECT c.user_id, c.cart_id, COUNT(ci.id) as item_count, SUM(ci.qty) as total_qty
            FROM carts c
            LEFT JOIN cart_items ci ON c.cart_id = ci.cart_id
            GROUP BY c.user_id, c.cart_id
            HAVING COUNT(ci.id) > 0
            LIMIT 5
        """)
        
        carts = cursor.fetchall() or []
        if not carts:
            print("No carts found")
            conn.close()
            return
        
        for cart in carts:
            user_id = cart.get('user_id') if hasattr(cart, 'get') else cart[0]
            cart_id = cart.get('cart_id') if hasattr(cart, 'get') else cart[1]
            item_count = cart.get('item_count') if hasattr(cart, 'get') else cart[2]
            total_qty = cart.get('total_qty') if hasattr(cart, 'get') else cart[3]
            
            print(f"\n  user_id={user_id}, cart_id={cart_id}")
            print(f"    item_count={item_count}, total_qty={total_qty}")
            
            # Check _db_cart_count
            computed_count = _db_cart_count(int(user_id))
            print(f"    _db_cart_count() = {computed_count}")
            
            if computed_count != total_qty:
                print(f"    ⚠ MISMATCH: DB sum={total_qty}, _db_cart_count={computed_count}")
            
            # Check _db_cart_items_full
            items = _db_cart_items_full(int(user_id)) or []
            rendered_count = sum(int(item.get('qty', 0) or 0) for item in items)
            print(f"    _db_cart_items_full() returned {len(items)} items, total qty={rendered_count}")
            
            # Show first 3 items
            for idx, item in enumerate(items[:3]):
                print(f"      {idx+1}. product_id={item.get('product_id')}, qty={item.get('qty')}, color={item.get('selected_color')}, size={item.get('selected_size')}")
        
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_cart()
