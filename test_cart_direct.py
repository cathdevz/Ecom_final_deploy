import sys
sys.path.append('.')
from app import get_supabase_client

client = get_supabase_client()
if client:
    print('=== TESTING CART DATA FETCHING ===')
    
    # Test fetching products
    print('\n1. Fetching sample products...')
    response = client.table('products').select('*').eq('is_archived', 0).limit(3).execute()
    products = response.data if hasattr(response, 'data') else []
    print(f'   Fetched {len(products)} products')
    
    if products:
        print('\n2. Product details:')
        for p in products:
            print(f'   - Product ID: {p.get("product_id")}')
            print(f'     Name: {p.get("product_name")}')
            print(f'     Price: {p.get("price")}')
            print(f'     Seller ID: {p.get("seller_id")}')
            print(f'     Image URL: {p.get("image_url")}')
    
    # Test fetching seller names
    if products:
        seller_ids = set(p.get('seller_id') for p in products if p.get('seller_id'))
        print(f'\n3. Seller IDs: {seller_ids}')
        
        if seller_ids:
            sellers_response = client.table('users').select('id, store_name').in_('id', list(seller_ids)).execute()
            sellers = sellers_response.data if hasattr(sellers_response, 'data') else []
            print(f'   Fetched {len(sellers)} sellers')
            for s in sellers:
                print(f'   - Seller ID: {s.get("id")}, Store Name: {s.get("store_name")}')
    
    # Test fetching product images
    if products:
        print('\n4. Fetching product images...')
        for p in products:
            try:
                img_response = client.table('product_images').select('*').eq('product_id', p['product_id']).order('is_primary', desc=True).order('image_id').limit(1).execute()
                images = img_response.data if hasattr(img_response, 'data') else []
                if images and len(images) > 0:
                    print(f'   - Product {p["product_id"]}: {images[0].get("image_url")}')
                else:
                    print(f'   - Product {p["product_id"]}: No images found, using default: {p.get("image_url")}')
            except Exception as e:
                print(f'   - Product {p["product_id"]}: Error fetching images: {e}')
    
    print('\n=== TEST COMPLETE ===')
