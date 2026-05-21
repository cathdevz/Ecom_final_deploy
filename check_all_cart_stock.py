import sys
sys.path.append('.')
from app import get_db_connection, _get_available_stock

conn = get_db_connection()
cursor = conn.cursor()

# Get all cart items
cursor.execute('SELECT id, cart_id, product_id, qty, selected_size, selected_color FROM cart_items')
cart_items = cursor.fetchall()

print("=== CHECKING ALL CART ITEMS FOR STOCK ===\n")

for item in cart_items:
    product_id = item['product_id']
    qty = item['qty']
    selected_size = item['selected_size']
    selected_color = item['selected_color']
    
    # Get product name
    cursor.execute('SELECT product_name, stocks FROM products WHERE product_id=%s', (product_id,))
    product = cursor.fetchone()
    
    if product:
        product_name = product['product_name']
        product_stock = product['stocks']
        
        # Get available stock
        available_stock = _get_available_stock(product_id, selected_size, selected_color)
        
        print(f"Cart Item ID: {item['id']}")
        print(f"  Product: {product_name} (ID: {product_id})")
        print(f"  Cart Qty: {qty}")
        print(f"  Selected Size: {selected_size}")
        print(f"  Selected Color: {selected_color}")
        print(f"  Product-level Stock: {product_stock}")
        print(f"  Available Stock: {available_stock}")
        
        if available_stock < qty:
            print(f"  ❌ INSUFFICIENT STOCK: {available_stock} < {qty}")
        else:
            print(f"  ✅ SUFFICIENT STOCK")
        print()

conn.close()
