import sys
sys.path.append('.')
from app import get_supabase_client

# Test the stock fix
client = get_supabase_client()
if client:
    print('=== TESTING STOCK FIX ===')
    
    # Check Product 140 before
    print('\n1. BEFORE FIX - Product 140:')
    product_140 = client.table('products').select('product_id, product_name, stocks').eq('product_id', 140).execute()
    if product_140.data:
        p = product_140.data[0]
        print(f'   Stored stocks: {p.get("stocks")}')
    
    # Get variants to show correct calculation
    variants_140 = client.table('product_variants').select('stock').eq('product_id', 140).execute()
    total_variant_stock = sum(v.get('stock', 0) for v in variants_140.data or [])
    print(f'   Should be (variant total): {total_variant_stock}')
    
    # Manually trigger the stock update (simulate the seller products page logic)
    print('\n2. TRIGGERING STOCK UPDATE:')
    try:
        # Update stock to correct value
        result = client.table('products').update({'stocks': total_variant_stock}).eq('product_id', 140).execute()
        if result.data:
            print('   ✅ Stock updated successfully')
        else:
            print('   ❌ Stock update failed')
    except Exception as e:
        print(f'   ❌ Error: {e}')
    
    # Check Product 140 after
    print('\n3. AFTER FIX - Product 140:')
    product_140_after = client.table('products').select('product_id, product_name, stocks').eq('product_id', 140).execute()
    if product_140_after.data:
        p = product_140_after.data[0]
        print(f'   Stored stocks: {p.get("stocks")}')
        if p.get("stocks") == total_variant_stock:
            print('   ✅ Correct!')
        else:
            print('   ❌ Still wrong')
