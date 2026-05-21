import sys
sys.path.append('.')
from app import get_supabase_client

def check_problem_products():
    client = get_supabase_client()
    if not client:
        print('❌ No Supabase connection')
        return
    
    print('=== CHECKING PROBLEM PRODUCTS IN DETAIL ===')
    
    # Check Product 140
    print('\n1. PRODUCT 140 DETAILED CHECK:')
    product_140 = client.table('products').select('*').eq('product_id', 140).execute()
    if product_140.data:
        p = product_140.data[0]
        print(f'   Product 140 in database:')
        print(f'   - Name: {p.get("product_name")}')
        print(f'   - Stored stocks: {p.get("stocks")}')
        print(f'   - Status: {p.get("status")}')
        
        # Check variants
        variants_140 = client.table('product_variants').select('*').eq('product_id', 140).execute()
        print(f'   - Found {len(variants_140.data or [])} variants')
        total_stock = 0
        for v in variants_140.data or []:
            stock = v.get('stock', 0)
            total_stock += stock
            print(f'     Variant {v.get("variant_id")}: {v.get("color_name")} {v.get("size_name")} - Stock: {stock}')
        print(f'   - Total variant stock: {total_stock}')
    
    # Check Product 2
    print('\n2. PRODUCT 2 DETAILED CHECK:')
    product_2 = client.table('products').select('*').eq('product_id', 2).execute()
    if product_2.data:
        p = product_2.data[0]
        print(f'   Product 2 in database:')
        print(f'   - Name: {p.get("product_name")}')
        print(f'   - Stored stocks: {p.get("stocks")}')
        print(f'   - Status: {p.get("status")}')
        
        # Check variants
        variants_2 = client.table('product_variants').select('*').eq('product_id', 2).execute()
        print(f'   - Found {len(variants_2.data or [])} variants')
        total_stock = 0
        for v in variants_2.data or []:
            stock = v.get('stock', 0)
            total_stock += stock
            print(f'     Variant {v.get("variant_id")}: {v.get("color_name")} {v.get("size_name")} - Stock: {stock}')
        print(f'   - Total variant stock: {total_stock}')
        
        # If no variants, this should be a simple stock product
        if len(variants_2.data or []) == 0:
            print(f'   - No variants found, should use simple stock: {p.get("stocks")}')
            expected_stock = p.get('stocks', 0)
        else:
            expected_stock = total_stock
        
        expected_status = 'sold out' if expected_stock == 0 else 'approved'
        print(f'   - Expected status: {expected_status}')
    
    # Check if there are any products with 0 stock that aren't sold out
    print('\n3. CHECKING PRODUCTS WITH 0 STOCK:')
    zero_stock_products = client.table('products').select('product_id, product_name, stocks, status').eq('stocks', 0).execute()
    print(f'   Found {len(zero_stock_products.data or [])} products with 0 stock')
    
    for p in zero_stock_products.data or []:
        pid = p.get('product_id')
        name = (p.get('product_name') or '')[:30]
        status = p.get('status')
        print(f'   Product {pid}: {name}... - Status: {status}')
        if status != 'sold out':
            print(f'      ❌ Should be "sold out" but is "{status}"')

if __name__ == '__main__':
    check_problem_products()
