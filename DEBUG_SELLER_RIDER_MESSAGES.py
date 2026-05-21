"""
Debug script to check seller-rider messages
Run this to see what's in the database and what the API returns
"""

import os
from supabase import create_client, Client

# Supabase credentials (update these with your actual values)
SUPABASE_URL = os.getenv("SUPABASE_URL", "YOUR_SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "YOUR_SUPABASE_KEY")

def debug_messages():
    print("\n" + "="*80)
    print("DEBUGGING SELLER-RIDER MESSAGES")
    print("="*80 + "\n")
    
    # Create Supabase client
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    # Get an order ID to test (you can change this)
    order_id = int(input("Enter order_id to debug: "))
    
    print(f"\n1. Checking order {order_id} details...")
    print("-" * 80)
    
    # Check order items
    items_response = supabase.table('customer_order_items').select('*').eq('order_id', order_id).execute()
    items = items_response.data or []
    
    print(f"Found {len(items)} order items:")
    for idx, item in enumerate(items):
        print(f"  Item {idx + 1}:")
        print(f"    - seller_id: {item.get('seller_id')}")
        print(f"    - rider_id: {item.get('rider_id')}")
        print(f"    - product_id: {item.get('product_id')}")
    
    # Get seller_id and rider_id
    seller_id = items[0].get('seller_id') if items else None
    rider_id = items[0].get('rider_id') if items else None
    
    print(f"\n  Seller ID: {seller_id}")
    print(f"  Rider ID: {rider_id}")
    
    if not rider_id:
        print("\n  ⚠️  WARNING: No rider assigned to this order!")
        return
    
    print(f"\n2. Checking ALL messages for order {order_id}...")
    print("-" * 80)
    
    # Get all messages for this order
    messages_response = supabase.table('messages').select('*').eq('order_id', order_id).order('created_at', asc=True).execute()
    all_messages = messages_response.data or []
    
    print(f"Found {len(all_messages)} total messages:")
    
    if not all_messages:
        print("  ❌ NO MESSAGES FOUND IN DATABASE!")
        print("  This means the rider hasn't sent any messages yet.")
        return
    
    for idx, msg in enumerate(all_messages):
        print(f"\n  Message {idx + 1}:")
        print(f"    - message_id: {msg.get('message_id')}")
        print(f"    - sender_id: {msg.get('sender_id')}")
        print(f"    - sender_role: {msg.get('sender_role')}")
        print(f"    - sender_name: {msg.get('sender_name')}")
        print(f"    - recipient_id: {msg.get('recipient_id')}")
        print(f"    - recipient_role: {msg.get('recipient_role')}")
        print(f"    - body: {msg.get('body')[:50]}..." if msg.get('body') else "    - body: (empty)")
        print(f"    - created_at: {msg.get('created_at')}")
    
    print(f"\n3. Filtering messages (seller-rider only)...")
    print("-" * 80)
    
    filtered_messages = []
    for msg in all_messages:
        sender_role = (msg.get('sender_role') or '').lower()
        
        if sender_role in ('rider', 'seller'):
            filtered_messages.append(msg)
            print(f"  ✅ INCLUDED: sender_role={sender_role}, body={msg.get('body', '')[:30]}")
        else:
            print(f"  ❌ EXCLUDED: sender_role={sender_role}, body={msg.get('body', '')[:30]}")
    
    print(f"\n  Total filtered messages: {len(filtered_messages)}")
    
    print(f"\n4. Checking what API would return...")
    print("-" * 80)
    
    # Simulate API response
    msgs = []
    for msg in filtered_messages:
        sender_role = (msg.get('sender_role') or '').lower()
        sender_id = msg.get('sender_id')
        
        is_from_seller = (sender_role == 'seller') or (sender_id == seller_id)
        display_role = 'seller' if is_from_seller else 'rider'
        
        msg_data = {
            'from': display_role,
            'text': msg.get('body', ''),
            'sender_name': msg.get('sender_name', 'Unknown'),
            'ts': msg.get('created_at')
        }
        msgs.append(msg_data)
        
        print(f"  Message: from={display_role}, text={msg_data['text'][:30]}")
    
    print(f"\n  API would return {len(msgs)} messages")
    
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print(f"Order ID: {order_id}")
    print(f"Seller ID: {seller_id}")
    print(f"Rider ID: {rider_id}")
    print(f"Total messages in DB: {len(all_messages)}")
    print(f"Filtered messages: {len(filtered_messages)}")
    print(f"API would return: {len(msgs)} messages")
    
    if len(msgs) == 0:
        print("\n⚠️  NO MESSAGES WOULD BE RETURNED!")
        print("Possible reasons:")
        print("  1. No messages in database for this order")
        print("  2. All messages have sender_role='buyer' (not rider/seller)")
        print("  3. Messages exist but filtering is wrong")
    else:
        print(f"\n✅ API should return {len(msgs)} messages")
        print("If messages still don't appear in web, check:")
        print("  1. Web server is restarted")
        print("  2. Browser cache is cleared")
        print("  3. JavaScript console for errors")
        print("  4. Network tab to see API response")
    
    print("\n" + "="*80 + "\n")

if __name__ == "__main__":
    try:
        debug_messages()
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
