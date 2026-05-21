#!/usr/bin/env python3
"""
Check cart items for user ID 48 from Supabase.
"""

import os
import sys
from dotenv import load_dotenv
from tabulate import tabulate

# Load environment variables
load_dotenv()

# Import the app to get Supabase functions
sys.path.insert(0, os.path.dirname(__file__))
from app import (
    get_supabase_client,
    _supabase_get_or_create_cart_id,
    _supabase_cart_count,
    _supabase_cart_items_full,
)

def check_user_cart(user_id):
    """Check and display cart items for a specific user."""
    print("\n" + "="*80)
    print(f"CHECKING CART FOR USER ID: {user_id}")
    print("="*80)
    
    client = get_supabase_client()
    if not client:
        print("❌ Supabase client not available!")
        return False
    
    try:
        # Get or create cart
        print(f"\n[1] Getting cart for user {user_id}...")
        cart_id = _supabase_get_or_create_cart_id(user_id)
        if not cart_id:
            print(f"    ❌ Failed to get cart for user {user_id}")
            return False
        print(f"    ✓ Cart ID: {cart_id}")
        
        # Get cart count
        print(f"\n[2] Getting cart count...")
        cart_count = _supabase_cart_count(user_id)
        print(f"    Total items in cart: {cart_count}")
        
        # Get full cart items
        print(f"\n[3] Fetching cart items...")
        cart_items = _supabase_cart_items_full(user_id)
        
        if not cart_items:
            print(f"    ℹ No items in cart for user {user_id}")
            return True
        
        print(f"    ✓ Found {len(cart_items)} items")
        
        # Display items in table format
        print("\n[4] CART ITEMS DETAILS:")
        print("-" * 80)
        
        table_data = []
        for item in cart_items:
            table_data.append([
                item.get('product_id'),
                item.get('product_name', 'N/A')[:40],
                item.get('seller_name', 'Unknown'),
                f"₱{item.get('price', 0):.2f}",
                item.get('qty'),
                item.get('selected_color') or '-',
                item.get('selected_size') or '-',
                f"₱{float(item.get('price', 0)) * int(item.get('qty', 0)):.2f}"
            ])
        
        headers = ['Product ID', 'Product Name', 'Seller', 'Price', 'Qty', 'Color', 'Size', 'Total']
        print(tabulate(table_data, headers=headers, tablefmt='grid'))
        
        # Calculate totals
        print("\n[5] CART SUMMARY:")
        print("-" * 80)
        total_items = len(cart_items)
        total_qty = sum(int(item.get('qty', 0)) for item in cart_items)
        total_price = sum(float(item.get('price', 0)) * int(item.get('qty', 0)) for item in cart_items)
        
        print(f"    Total Products: {total_items}")
        print(f"    Total Quantity: {total_qty}")
        print(f"    Total Price: ₱{total_price:.2f}")
        
        # Query Supabase directly for verification
        print("\n[6] VERIFYING FROM SUPABASE:")
        print("-" * 80)
        
        # Get cart from Supabase
        cart_response = client.table('carts').select('*').eq('user_id', user_id).execute()
        carts = cart_response.data if hasattr(cart_response, 'data') else []
        
        if carts:
            cart = carts[0]
            print(f"    Cart ID: {cart.get('cart_id')}")
            print(f"    User ID: {cart.get('user_id')}")
            print(f"    Created: {cart.get('created_at', 'N/A')}")
            print(f"    Updated: {cart.get('updated_at', 'N/A')}")
            
            # Get items from Supabase
            items_response = client.table('cart_items').select('*').eq('cart_id', cart.get('cart_id')).execute()
            items = items_response.data if hasattr(items_response, 'data') else []
            
            print(f"\n    Items in Supabase: {len(items)}")
            for idx, item in enumerate(items, 1):
                print(f"      {idx}. Product {item.get('product_id')}: qty={item.get('qty')}, " +
                      f"color={item.get('selected_color')}, size={item.get('selected_size')}")
        else:
            print("    ⚠ No cart found in Supabase for this user")
        
        print("\n" + "="*80)
        print("✓ CART CHECK COMPLETE")
        print("="*80 + "\n")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    check_user_cart(48)
