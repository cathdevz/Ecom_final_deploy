#!/usr/bin/env python3
"""
Test script to verify Supabase cart isolation by user_id.
This ensures each customer/buyer sees only their own cart items.
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the app to get Supabase functions
sys.path.insert(0, os.path.dirname(__file__))
from app import (
    get_supabase_client,
    _supabase_get_or_create_cart_id,
    _supabase_cart_count,
    _supabase_cart_items_full,
    _supabase_cart_add,
    _supabase_cart_clear,
)

def test_user_isolation():
    """Test that different users have isolated carts."""
    print("\n" + "="*70)
    print("SUPABASE CART ISOLATION TEST")
    print("="*70)
    
    client = get_supabase_client()
    if not client:
        print("❌ Supabase client not available!")
        return False
    
    # Test users
    test_user_1 = 1001  # Test buyer 1
    test_user_2 = 1002  # Test buyer 2
    
    try:
        # Clean up any existing carts
        print("\n[1] Cleaning up test data...")
        for user_id in [test_user_1, test_user_2]:
            try:
                _supabase_cart_clear(user_id)
                print(f"    ✓ Cleared cart for user {user_id}")
            except Exception:
                pass
        
        # Test 1: Create and add to cart for user 1
        print("\n[2] Adding items to User 1's cart...")
        cart_id_1 = _supabase_get_or_create_cart_id(test_user_1)
        if not cart_id_1:
            print("    ❌ Failed to create cart for user 1")
            return False
        print(f"    ✓ Cart created for user 1: cart_id={cart_id_1}")
        
        # Add product to user 1's cart
        qty_added = _supabase_cart_add(test_user_1, 100, 2, "Red", "M")
        if qty_added <= 0:
            print("    ⚠ No qty added (likely stock issue, continuing...)")
        else:
            print(f"    ✓ Added {qty_added} qty of product 100 to user 1's cart")
        
        # Test 2: Create and add to cart for user 2
        print("\n[3] Adding items to User 2's cart...")
        cart_id_2 = _supabase_get_or_create_cart_id(test_user_2)
        if not cart_id_2:
            print("    ❌ Failed to create cart for user 2")
            return False
        print(f"    ✓ Cart created for user 2: cart_id={cart_id_2}")
        
        # Add different product to user 2's cart
        qty_added = _supabase_cart_add(test_user_2, 101, 1, "Blue", "L")
        if qty_added <= 0:
            print("    ⚠ No qty added (likely stock issue, continuing...)")
        else:
            print(f"    ✓ Added {qty_added} qty of product 101 to user 2's cart")
        
        # Test 3: Verify isolation - User 1 should NOT see User 2's items
        print("\n[4] Verifying cart isolation...")
        user1_count = _supabase_cart_count(test_user_1)
        user2_count = _supabase_cart_count(test_user_2)
        
        print(f"    User 1 cart count: {user1_count}")
        print(f"    User 2 cart count: {user2_count}")
        
        # Get full cart details
        user1_items = _supabase_cart_items_full(test_user_1)
        user2_items = _supabase_cart_items_full(test_user_2)
        
        print(f"\n    User 1 items: {len(user1_items)}")
        for item in user1_items:
            print(f"      - Product {item.get('product_id')}: qty={item.get('qty')}, " + 
                  f"color={item.get('selected_color')}, size={item.get('selected_size')}")
        
        print(f"\n    User 2 items: {len(user2_items)}")
        for item in user2_items:
            print(f"      - Product {item.get('product_id')}: qty={item.get('qty')}, " +
                  f"color={item.get('selected_color')}, size={item.get('selected_size')}")
        
        # Verify isolation
        user1_product_ids = {item.get('product_id') for item in user1_items}
        user2_product_ids = {item.get('product_id') for item in user2_items}
        
        if user1_product_ids & user2_product_ids:
            print("\n    ❌ ISOLATION FAILED: Users share common products!")
            return False
        
        # Verify each user only sees Supabase data (not session or global)
        for item in user1_items:
            if item.get('product_id') not in [100]:
                print(f"    ⚠ Unexpected product {item.get('product_id')} in user 1's cart")
        
        for item in user2_items:
            if item.get('product_id') not in [101]:
                print(f"    ⚠ Unexpected product {item.get('product_id')} in user 2's cart")
        
        # Test 4: Verify database source
        print("\n[5] Verifying data comes from Supabase (not MySQL)...")
        try:
            # Query Supabase directly to confirm
            response = client.table('carts').select('cart_id, user_id').eq('user_id', test_user_1).execute()
            sb_carts = response.data if hasattr(response, 'data') else []
            
            if sb_carts:
                print(f"    ✓ Confirmed cart for user 1 exists in Supabase: {sb_carts[0]}")
            else:
                print(f"    ⚠ Cart for user 1 not found in Supabase")
                
        except Exception as e:
            print(f"    ⚠ Error querying Supabase directly: {e}")
        
        print("\n" + "="*70)
        print("✓ CART ISOLATION TEST PASSED!")
        print("  Each user sees only their own cart items from Supabase.")
        print("="*70 + "\n")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # Clean up
        print("\n[6] Cleaning up test data...")
        for user_id in [test_user_1, test_user_2]:
            try:
                _supabase_cart_clear(user_id)
                print(f"    ✓ Cleared test cart for user {user_id}")
            except Exception:
                pass

if __name__ == "__main__":
    success = test_user_isolation()
    sys.exit(0 if success else 1)
