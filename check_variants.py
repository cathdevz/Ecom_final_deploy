import sys
sys.path.append('.')
from app import get_supabase_client

client = get_supabase_client()
if client:
    print('=== CHECKING PRODUCT 140 VARIANTS ACTUALLY ===')
    
    # Get ALL variants for product 140
    variants_140 = client.table('product_variants').select('*').eq('product_id', 140).execute()
    print(f'Found {len(variants_140.data or [])} variants')
    
    # Check first few variants
    for i, v in enumerate(variants_140.data or []):
        if i >= 5:  # Show first 5 only
            break
        print(f'  Variant {v.get("variant_id")}: {v.get("color_name")} {v.get("size_name")} - Stock: {v.get("stock")}')
    
    # Count actual stock
    actual_stock = 0
    for v in variants_140.data or []:
        stock = int(v.get('stock', 0)) or 0
        actual_stock += stock
    
    print(f'Actual total stock from variants: {actual_stock}')
    
    # The issue might be that some variants have 0 stock
    zero_stock_variants = [v for v in variants_140.data or [] if int(v.get('stock', 0)) or 0 == 0]
    non_zero_stock_variants = [v for v in variants_140.data or [] if int(v.get('stock', 0)) or 0 > 0]
    
    print(f'Variants with 0 stock: {len(zero_stock_variants)}')
    print(f'Variants with >0 stock: {len(non_zero_stock_variants)}')
    
    if len(non_zero_stock_variants) > 0:
        non_zero_total = sum(int(v.get('stock', 0)) or 0 for v in non_zero_stock_variants)
        print(f'Stock from non-zero variants: {non_zero_total}')
