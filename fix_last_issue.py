import sys
sys.path.append('.')
from app import get_supabase_client

client = get_supabase_client()
if client:
    print('=== FINDING REMAINING ISSUE ===')
    
    # Find the one problematic product
    all_products = client.table('products').select('product_id, product_name, stocks, sales, status').execute()
    all_variants = client.table('product_variants').select('product_id, stock').execute()
    all_orders = client.table('customer_order_items').select('product_id, qty, status').execute()
    
    # Calculate expected values
    variant_stocks = {}
    for v in all_variants.data or []:
        pid = v.get('product_id')
        stock = int(v.get('stock', 0)) or 0
        variant_stocks[pid] = variant_stocks.get(pid, 0) + stock
    
    order_sales = {}
    for o in all_orders.data or []:
        pid = o.get('product_id')
        qty = int(o.get('qty', 0)) or 0
        status = o.get('status')
        if status in ['completed', 'delivered']:
            order_sales[pid] = order_sales.get(pid, 0) + qty
    
    # Find the problematic product
    for p in all_products.data or []:
        pid = p.get('product_id')
        stored_stocks = p.get('stocks', 0)
        stored_sales = p.get('sales', 0)
        current_status = p.get('status', '')
        
        calculated_stocks = variant_stocks.get(pid, stored_stocks)
        calculated_sales = order_sales.get(pid, 0)
        expected_status = 'sold out' if calculated_stocks == 0 else 'approved'
        
        if not (stored_stocks == calculated_stocks and 
            stored_sales == calculated_sales and 
            current_status == expected_status):
            
            print(f'Problematic Product {pid}:')
            print(f'  Name: {p.get("product_name")}')
            print(f'  Stored stocks: {stored_stocks}')
            print(f'  Calculated stocks: {calculated_stocks}')
            print(f'  Stored sales: {stored_sales}')
            print(f'  Calculated sales: {calculated_sales}')
            print(f'  Current status: {current_status}')
            print(f'  Expected status: {expected_status}')
            
            # Fix it
            print(f'  Fixing stock to {calculated_stocks}...')
            result = client.table('products').update({'stocks': calculated_stocks}).eq('product_id', pid).execute()
            if result.data:
                print(f'  ✅ Fixed stock')
            else:
                print(f'  ❌ Failed to fix stock')
            break
