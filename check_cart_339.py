import sys
sys.path.append('.')
from app import get_db_connection

conn = get_db_connection()
cursor = conn.cursor()
cursor.execute('SELECT id, product_id, qty, selected_size, selected_color FROM cart_items WHERE product_id=%s', (339,))
print('Cart items for product 339:')
for item in cursor.fetchall():
    print(item)
conn.close()
