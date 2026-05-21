#!/usr/bin/env python3
from supabase import create_client

url = 'https://lcifhdhhbdkuhqlnfkek.supabase.co'
key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxjaWZoZGhoYmRrdWhxbG5ma2VrIiwicm9sZSI6ImFub24iLCJpYXQiOjE3MDAwMDAwMDAsImV4cCI6MTkwMDAwMDAwMH0.test'

client = create_client(url, key)

# Check customer_orders table for order_no format
response = client.table('customer_orders').select('id, order_no').limit(10).execute()
print("Sample orders from database:")
for row in response.data:
    print(f"  id={row['id']}, order_no={row['order_no']}")

print("\nLooking for order_no starting with 'ORD':")
response = client.table('customer_orders').select('id, order_no').ilike('order_no', 'ORD%').limit(5).execute()
print(f"  Found {len(response.data)} orders")
for row in response.data[:3]:
    print(f"    id={row['id']}, order_no={row['order_no']}")
