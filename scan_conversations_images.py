from app import get_supabase_client
import re

client = get_supabase_client()
if not client:
    print('No supabase client')
    exit(1)

buyer_id = 48
print('Finding conversations for buyer_id=', buyer_id)
conv_resp = client.table('conversations').select('conversation_id, seller_id').eq('buyer_id', int(buyer_id)).execute()
convs = conv_resp.data or []
print('Conversations found:', len(convs))

all_messages = []
for c in convs:
    cid = c['conversation_id']
    msgs = client.table('messages').select('conversation_id,body,sender_role,created_at,sender_id').eq('conversation_id', cid).order('created_at').execute()
    for m in (msgs.data or []):
        all_messages.append(m)

print('Total messages fetched:', len(all_messages))

# detection patterns
ord_pattern = re.compile(r'\b(ORD[-#][A-Za-z0-9_-]+)\b', re.IGNORECASE)
num_pattern = re.compile(r'[Oo]rder\s*[#:*]?\s*(\d+_\d+|\d+(?=\D|$))')

failures = []
resolved = 0

for m in all_messages:
    body = (m.get('body') or '')
    match = ord_pattern.search(body)
    if not match:
        match = num_pattern.search(body)
    if not match:
        continue
    raw = match.group(1)
    raw = raw.strip().rstrip('.,;:!?)"]}')
    # build candidates like in app
    candidates = []
    if raw.upper().startswith(('ORD-', 'ORD#')):
        clean = re.sub(r'-\d+$', '', raw)
        for candidate in (
            clean,
            raw,
            clean.replace('ORD#', 'ORD-'),
            clean.replace('ORD-', 'ORD#'),
            clean[4:] if clean.upper().startswith('ORD-') else None,
            clean[4:] if clean.upper().startswith('ORD#') else None,
            f'ORD-{clean}' if not clean.upper().startswith(('ORD-', 'ORD#')) else None,
        ):
            if candidate and candidate not in candidates:
                candidates.append(candidate)
    else:
        candidates.append(raw)

    found = None
    found_order = None
    for c in candidates:
        try:
            resp = client.table('customer_orders').select('id,order_no').eq('order_no', c).limit(1).execute()
            rows = resp.data or []
            if rows:
                found = rows[0]
                break
            resp = client.table('customer_orders').select('id,order_no').ilike('order_no', f'%{c}%').limit(1).execute()
            rows = resp.data or []
            if rows:
                found = rows[0]
                break
        except Exception as e:
            print('DB error when searching order for', c, e)
    if not found:
        failures.append((m, candidates))
        continue
    order_id = found.get('id')
    # fetch product
    item_resp = client.table('customer_order_items').select('product_id').eq('order_id', order_id).limit(1).execute()
    items = item_resp.data or []
    if not items:
        failures.append((m, candidates))
        continue
    pid = items[0].get('product_id')
    prod = client.table('products').select('product_id,product_name,image_url').eq('product_id', pid).limit(1).execute()
    prod_rows = prod.data or []
    if not prod_rows:
        failures.append((m, candidates))
        continue
    image_url = prod_rows[0].get('image_url') or ''
    if not image_url:
        img_resp = client.table('product_images').select('image_url').eq('product_id', pid).eq('is_primary', True).limit(1).execute()
        img_rows = img_resp.data or []
        if img_rows:
            image_url = img_rows[0].get('image_url') or ''
    if not image_url:
        failures.append((m, candidates))
        continue
    resolved += 1

print('\nScan complete')
print('Resolved messages with images:', resolved)
print('Failures (no image found):', len(failures))
for f in failures[:20]:
    m, cand = f
    print('---')
    print('Message id:', m.get('id'))
    print('Body:', (m.get('body') or '')[:200])
    print('Candidates:', cand)

print('Done')
