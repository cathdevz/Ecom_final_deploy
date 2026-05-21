from app import get_supabase_client
import re

client = get_supabase_client()
if not client:
    print('No supabase client')
    exit(1)

orders_to_test = [
    'ORD-1778964761075-52',
    'ORD-1778964761075',
    '3_52',
]

for raw in orders_to_test:
    print('\nTesting:', raw)
    clean = raw
    if raw.upper().startswith(('ORD-', 'ORD#')):
        clean = re.sub(r'-\d+$', '', raw)
    candidates = []
    if clean.upper().startswith(('ORD-', 'ORD#')):
        candidates.extend([clean, raw, clean.replace('ORD#','ORD-'), clean.replace('ORD-','ORD#')])
        if clean.upper().startswith('ORD-'):
            candidates.append(clean[4:])
        if clean.upper().startswith('ORD#'):
            candidates.append(clean[4:])
        if not clean.upper().startswith(('ORD-','ORD#')):
            candidates.append('ORD-'+clean)
    else:
        candidates.append(raw)
    print('Candidates:', candidates)
    found = None
    for c in candidates:
        try:
            resp = client.table('customer_orders').select('id,order_no').eq('order_no', c).limit(1).execute()
            rows = resp.data or []
            if rows:
                print('Exact match for candidate', c, '->', rows[0])
                found = rows[0]
                break
            # try ilike
            resp = client.table('customer_orders').select('id,order_no').ilike('order_no', f'%{c}%').limit(1).execute()
            rows = resp.data or []
            if rows:
                print('ILike match for candidate', c, '->', rows[0])
                found = rows[0]
                break
        except Exception as e:
            print('DB error for candidate', c, e)
    if not found:
        print('No customer_orders found for', raw)
    else:
        order_id = found.get('id')
        print('Found order id:', order_id)
        try:
            item_resp = client.table('customer_order_items').select('product_id').eq('order_id', order_id).limit(1).execute()
            items = item_resp.data or []
            if items:
                pid = items[0].get('product_id')
                print('Product id:', pid)
                prod = client.table('products').select('product_id,product_name,image_url').eq('product_id', pid).limit(1).execute()
                prod_rows = prod.data or []
                print('Product row:', prod_rows)
                img = None
                if prod_rows:
                    img = prod_rows[0].get('image_url')
                if not img:
                    img_resp = client.table('product_images').select('image_url').eq('product_id', pid).eq('is_primary', True).limit(1).execute()
                    img_rows = img_resp.data or []
                    print('Product images:', img_rows)
            else:
                print('No items for order')
        except Exception as e:
            print('DB error fetching items', e)

print('\nDone')
