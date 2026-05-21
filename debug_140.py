import sys
sys.path.append('.')
from app import get_supabase_client

client = get_supabase_client()
if client:
    print('=== DEBUGGING PRODUCT 140 ===')
    
    # Check current state
    product_140 = client.table('products').select('*').eq('product_id', 140).execute()
    if product_140.data:
        p = product_140.data[0]
        print(f'Product 140 in database:')
        print(f'  - Stored stocks: {p.get("stocks")}')
        print(f'  - Status: {p.get("status")}')
    
    # Check variants
    variants_140 = client.table('product_variants').select('*').eq('product_id', 140).execute()
    print(f'Found {len(variants_140.data or [])} variants')
    
    total_stock = 0
    for v in variants_140.data or []:
        stock = v.get('stock', 0)
        total_stock += stock
        print(f'  Variant {v.get("variant_id")}: {v.get("color_name")} {v.get("size_name")} - Stock: {stock}')
    
    print(f'Total variant stock: {total_stock}')
    print(f'Expected status: {"sold out" if total_stock == 0 else "approved"}')
    
    # If there's a discrepancy, update the database
    if p.get('stocks') != total_stock:
        print(f'UPDATING: {p.get("stocks")} -> {total_stock}')
        result = client.table('products').update({'stocks': total_stock}).eq('product_id', 140).execute()
        if result.data:
            print('✅ Updated successfully')
        else:
            print('❌ Update failed')
