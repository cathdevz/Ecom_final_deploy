import sys
sys.path.append('.')
from app import get_db_connection

def sync_product_stocks():
    """Sync product-level stocks with the sum of their variant stocks"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print("=== SYNCING PRODUCT STOCKS WITH VARIANT STOCKS ===\n")
    
    # Get all products that have variants
    cursor.execute("""
        SELECT DISTINCT p.product_id, p.product_name, p.stocks
        FROM products p
        INNER JOIN product_variants v ON p.product_id = v.product_id
        WHERE p.is_archived = 0
    """)
    products = cursor.fetchall()
    
    updated_count = 0
    for product in products:
        product_id = product['product_id']
        product_name = product['product_name']
        current_stock = product['stocks']
        
        # Calculate total variant stock (fetch all variants and sum in Python)
        cursor.execute("""
            SELECT stock
            FROM product_variants
            WHERE product_id = %s
        """, (product_id,))
        variants = cursor.fetchall()
        variant_stock = sum(v['stock'] for v in variants if v['stock'] is not None)
        
        if current_stock != variant_stock:
            print(f"Product {product_id} ({product_name}):")
            print(f"  Current stock: {current_stock}")
            print(f"  Variant stock: {variant_stock}")
            print(f"  Updating...")
            
            cursor.execute("""
                UPDATE products
                SET stocks = %s
                WHERE product_id = %s
            """, (variant_stock, product_id))
            updated_count += 1
            print(f"  ✅ Updated\n")
        else:
            print(f"Product {product_id} ({product_name}): Already in sync ({current_stock})\n")
    
    conn.commit()
    conn.close()
    
    print(f"=== SUMMARY ===")
    print(f"Total products checked: {len(products)}")
    print(f"Products updated: {updated_count}")

if __name__ == '__main__':
    sync_product_stocks()
