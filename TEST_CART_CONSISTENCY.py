#!/usr/bin/env python3
"""
Test script to verify cart count consistency across all paths
Run this after loading the app to check logs
"""

import sys
sys.path.insert(0, r'c:\Users\arian\OneDrive\Desktop\final\ecom_final-webby-main')

print("\n" + "="*70)
print("CART DATA CONSISTENCY TEST")
print("="*70)
print("\nTo verify cart consistency, perform these steps:")
print("\n1. LOGIN as a customer")
print("2. CHECK the cart badge count on home page (should show quantity total)")
print("3. GO TO /cart page")
print("4. VERIFY items are displayed with correct quantities")
print("5. CHECK the count matches home page badge")
print("\nExpected behavior:")
print("  - Home badge shows: SUM(qty) from Supabase cart_items")
print("  - Cart page shows: same items with same quantities")
print("  - Both should be reading from Supabase database")
print("\nIf there's a mismatch:")
print("  - Check Flask logs for:")
print("    [HOME] Cart count from DB for user_id=...: X")
print("    [/cart/count API] user_id=..., db_count=...")
print("    [cart_view] rendered items total qty: Y")
print("    [cart_view] _db_cart_count(): X")
print("\nIf X != Y, there's a data consistency issue.")
print("="*70)
