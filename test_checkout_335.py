import sys
sys.path.append('.')
from app import get_db_connection, _deduct_stock

# Test stock deduction for product 335 (Classic Casual Shirt)
conn = get_db_connection()
cursor = conn.cursor()

print("=== TESTING STOCK DEDUCTION FOR PRODUCT 335 ===\n")

# Get current stock
cursor.execute('SELECT product_id, product_name, stocks FROM products WHERE product_id=%s', (335,))
product = cursor.fetchone()
if product:
    print(f"Product: {product['product_name']} (ID: {product['product_id']})")
    print(f"Current stock: {product['stocks']}")
    
    # Check if it has variants
    cursor.execute('SELECT size_name, color_name, stock FROM product_variants WHERE product_id=%s', (335,))
    variants = cursor.fetchall()
    print(f"Number of variants: {len(variants)}")
    if variants:
        for v in variants[:5]:  # Show first 5
            print(f"  - Size: {v['size_name']}, Color: {v['color_name']}, Stock: {v['stock']}")
    
    # Check if it has sizes
    cursor.execute('SELECT size_name, quantity FROM product_sizes WHERE product_id=%s', (335,))
    sizes = cursor.fetchall()
    print(f"Number of sizes: {len(sizes)}")
    
    print("\n=== TESTING STOCK DEDUCTION ===")
    print("Testing: Deduct 2 units with no size/color selected")
    
    # Test the actual deduction function
    cursor = conn.cursor()  # Fresh cursor
    success = _deduct_stock(cursor, 335, 2, None, None)
    print(f"Result: {'SUCCESS' if success else 'FAILED'}")
    
    if not success:
        print("Stock deduction failed!")
    else:
        print("Stock deduction succeeded!")
        # Rollback the test
        conn.rollback()
        print("Test transaction rolled back")
else:
    print("Product 335 not found")

conn.close()
