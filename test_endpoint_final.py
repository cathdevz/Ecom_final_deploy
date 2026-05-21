#!/usr/bin/env python
import sys
sys.path.insert(0, '.')
from app import app
import json

# Create a test client
client = app.test_client()

# Simulate buyer login session
with client:
    with client.session_transaction() as sess:
        sess['user_id'] = 48
        sess['buyer_id'] = 48
        sess['role'] = 'buyer'
    
    # Test the endpoint
    response = client.get('/api/buyer/orders/details?order_id=61&seller_id=55')
    print(f'Status Code: {response.status_code}')
    
    data = response.get_json()
    if response.status_code == 200:
        print(f'✓ SUCCESS - Order details loaded!')
        print(f'  Order No: {data.get("order_no")}')
        print(f'  Status: {data.get("status")}')
        print(f'  Total: ₱{data.get("total")}')
        print(f'  Items: {len(data.get("items", []))} items')
        if data.get('items'):
            for i, item in enumerate(data['items'], 1):
                print(f'    Item {i}: {item.get("product_name")} - Seller: {item.get("seller_name")}')
    else:
        print(f'✗ Error: {data}')
