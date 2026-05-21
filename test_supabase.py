#!/usr/bin/env python3
"""Test script to verify Supabase connection and reported_accounts data"""

import requests
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "https://lcifhdhhbdkuhqlnfkek.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxjaWZoZGhoYmRrdWhxbG5ma2VrIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzA4NzE1MTYsImV4cCI6MjA4NjQ0NzUxNn0.L-eFf2AQYrK90vzT3SjaQ_Npr5MVwHRAWJGZlWegOBc")

headers = {
    "apikey": SUPABASE_KEY,
    "Content-Type": "application/json",
}

print("=" * 80)
print("TESTING SUPABASE CONNECTION")
print("=" * 80)

# Test 1: Check reported_accounts table
print("\n1. Checking reported_accounts table...")
reported_url = f"{SUPABASE_URL}/rest/v1/reported_accounts?select=*&limit=10&order=created_at.desc"
print(f"   URL: {reported_url}")

try:
    response = requests.get(reported_url, headers=headers, timeout=10)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"   Records: {len(data)}")
        if data:
            print(f"   First record: {data[0]}")
    else:
        print(f"   Error: {response.text}")
except Exception as e:
    print(f"   Exception: {e}")

# Test 2: Check users table
print("\n2. Checking users table (first 5)...")
users_url = f"{SUPABASE_URL}/rest/v1/users?select=id,email,role,status&limit=5"
print(f"   URL: {users_url}")

try:
    response = requests.get(users_url, headers=headers, timeout=10)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"   Records: {len(data)}")
        for user in data:
            print(f"   - ID: {user.get('id')}, Email: {user.get('email')}, Role: {user.get('role')}, Status: {user.get('status')}")
    else:
        print(f"   Error: {response.text}")
except Exception as e:
    print(f"   Exception: {e}")

# Test 3: Check count of reported accounts
print("\n3. Checking reported_accounts count...")
count_url = f"{SUPABASE_URL}/rest/v1/reported_accounts?select=count(*)"
print(f"   URL: {count_url}")

try:
    response = requests.get(count_url, headers=headers, timeout=10)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"   Count: {data}")
    else:
        print(f"   Error: {response.text}")
except Exception as e:
    print(f"   Exception: {e}")

print("\n" + "=" * 80)
