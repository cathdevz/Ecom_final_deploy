import sys
sys.path.append('.')
from app import get_supabase_client

def fix_remaining_issues():
    client = get_supabase_client()
    if not client:
        print('❌ No Supabase connection')
        return
    
    print('=== FIXING REMAINING ISSUES ===')
    
    # Fix Product 140 stock (should be 240, not 32)
    print('\n1. FIXING PRODUCT 140 STOCK:')
    try:
        result = client.table('products').update({'stocks': 240}).eq('product_id', 140).execute()
        if result.data:
            print('   ✅ Updated Product 140 stocks: 32 -> 240')
        else:
            print('   ❌ Failed to update Product 140 stocks')
    except Exception as e:
        print(f'   ❌ Error updating Product 140: {e}')
    
    # Fix Product 2 status (should be 'sold out' since no variants and stock should be 0)
    print('\n2. FIXING PRODUCT 2:')
    print('   - This product has no variants, so it should use simple stock')
    print('   - Setting stock to 0 and status to sold out')
    
    try:
        # Update both stock and status
        result = client.table('products').update({'stocks': 0, 'status': 'sold out'}).eq('product_id', 2).execute()
        if result.data:
            print('   ✅ Updated Product 2: stock=0, status=sold out')
        else:
            print('   ❌ Failed to update Product 2')
    except Exception as e:
        print(f'   ❌ Error updating Product 2: {e}')
    
    # Verify the fixes
    print('\n3. VERIFYING FIXES:')
    for pid in [140, 2]:
        print(f'\n   Checking Product {pid}:')
        
        product = client.table('products').select('product_id, product_name, stocks, sales, status').eq('product_id', pid).execute()
        if product.data:
            p = product.data[0]
            name = (p.get('product_name') or '')[:30]
            stocks = p.get('stocks')
            status = p.get('status')
            
            print(f'      Name: {name}...')
            print(f'      Stocks: {stocks}')
            print(f'      Status: {status}')
            
            # Check variants
            variants = client.table('product_variants').select('stock').eq('product_id', pid).execute()
            if variants.data:
                total_variant_stock = sum(v.get('stock', 0) for v in variants.data)
                print(f'      Variant stock: {total_variant_stock}')
                expected_status = 'sold out' if total_variant_stock == 0 else 'approved'
            else:
                print(f'      No variants (simple stock product)')
                expected_status = 'sold out' if stocks == 0 else 'approved'
            
            print(f'      Expected status: {expected_status}')
            if status == expected_status:
                print('      Status correct: ✅')
            else:
                print('      Status correct: ❌')

if __name__ == '__main__':
    fix_remaining_issues()
