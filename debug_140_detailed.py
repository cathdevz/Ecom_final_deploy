import sys
sys.path.append('.')
from app import get_supabase_client

client = get_supabase_client()
if client:
    print('=== DEBUGGING PRODUCT 140 STOCK ISSUE ===')
    
    # Check variants again
    variants_140 = client.table('product_variants').select('variant_id, stock').eq('product_id', 140).execute()
    print(f'Found {len(variants_140.data or [])} variants')
    
    total_stock = 0
    for v in variants_140.data or []:
        stock = v.get('stock', 0)
        total_stock += stock
        print(f'  Variant {v.get("variant_id")}: stock={stock}')
    
    print(f'Total variant stock: {total_stock}')
    
    # Check current product stock
    product_140 = client.table('products').select('stocks').eq('product_id', 140).execute()
    if product_140.data:
        print(f'Current product stock: {product_140.data[0].get("stocks")}')
    
    # The issue might be that we're using wrong logic
    print('\nISSUE ANALYSIS:')
    print('- Product 140 HAS variants (30 variants)')
    print('- Should use VARIANT stock (240)')
    print('- But code might be using SIMPLE stock (32)')
    print('- This suggests product_with_variants logic is failing')
