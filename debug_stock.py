import sys
sys.path.append('.')
from app import get_supabase_client

def debug_stock_issue():
    client = get_supabase_client()
    if not client:
        print('❌ No Supabase connection')
        return
    
    print('=== DEBUGGING STOCK CALCULATION ISSUE ===')
    
    # Check a sample product that might have issues
    print('\n1. CHECKING PRODUCT 140 (known issue):')
    
    # Get product data
    product_140 = client.table('products').select('product_id, product_name, stocks').eq('product_id', 140).execute()
    if product_140.data:
        p = product_140.data[0]
        print(f'   Product 140 stored stocks: {p.get("stocks")}')
    
    # Get variants
    variants_140 = client.table('product_variants').select('variant_id, stock').eq('product_id', 140).execute()
    print(f'   Found {len(variants_140.data or [])} variants')
    
    total_variant_stock = 0
    for v in variants_140.data or []:
        stock = v.get('stock', 0)
        total_variant_stock += stock
        if total_variant_stock <= 5:  # Show first few
            print(f'     Variant {v.get("variant_id")}: stock={stock}')
    
    print(f'   Total variant stock: {total_variant_stock}')
    
    # The issue is in the logic - let me explain
    print('\n2. THE PROBLEM:')
    print('   The current code:')
    print('   - Calculates stock from variants correctly')
    print('   - But then overwrites it with simple stock for products WITHOUT variants')
    print('   - The issue might be in how products_with_variants is determined')
    
    # Check if product 140 is correctly identified as having variants
    print('\n3. CHECKING VARIANT DETECTION:')
    all_variants = client.table('product_variants').select('product_id').eq('product_id', 140).execute()
    print(f'   Product 140 has {len(all_variants.data or [])} variants in database')
    
    if len(all_variants.data or []) > 0:
        print('   ✅ Product 140 SHOULD be detected as having variants')
        print('   ✅ Should use variant stock (32), not simple stock')
    else:
        print('   ❌ Product 140 is NOT detected as having variants')
        print('   ❌ This is why it uses simple stock')

if __name__ == '__main__':
    debug_stock_issue()
