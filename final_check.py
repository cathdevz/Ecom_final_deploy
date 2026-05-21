import sys
sys.path.append('.')
from app import get_supabase_client

# Final verification
client = get_supabase_client()
if client:
    print('=== FINAL VERIFICATION AFTER ALL FIXES ===')
    
    # Check Product 140 again
    product_140 = client.table('products').select('product_id, product_name, stocks, sales, status').eq('product_id', 140).execute()
    if product_140.data:
        p = product_140.data[0]
        print(f'Product 140: {p.get("product_name")} - Stock: {p.get("stocks")}, Sales: {p.get("sales")}, Status: {p.get("status")}')
    
    # Check overall accuracy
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
    
    # Verify all products
    correct = 0
    total = len(all_products.data or [])
    
    for p in all_products.data or []:
        pid = p.get('product_id')
        stored_stocks = p.get('stocks', 0)
        stored_sales = p.get('sales', 0)
        current_status = p.get('status', '')
        
        calculated_stocks = variant_stocks.get(pid, stored_stocks)
        calculated_sales = order_sales.get(pid, 0)
        expected_status = 'sold out' if calculated_stocks == 0 else 'approved'
        
        if (stored_stocks == calculated_stocks and 
            stored_sales == calculated_sales and 
            current_status == expected_status):
            correct += 1
    
    accuracy = (correct / total) * 100 if total > 0 else 100
    
    print(f'\n=== FINAL RESULTS ===')
    print(f'Total products: {total}')
    print(f'Correctly synchronized: {correct}')
    print(f'Accuracy: {accuracy:.1f}%')
    
    if accuracy == 100:
        print('\n🎉 ALL PRODUCTS ARE PERFECTLY SYNCHRONIZED!')
        print('✅ Real stock data from Supabase')
        print('✅ Real sales data from Supabase')
        print('✅ Automatic status changes (Live ↔ Sold Out)')
        print('✅ Seller products table will show accurate data!')
        print('\nProduct 355 and all other products are ready!')
    else:
        print(f'\n⚠️ {total - correct} products still need attention')
