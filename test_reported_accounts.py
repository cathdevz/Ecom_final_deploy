#!/usr/bin/env python3
"""
Test script for Reported Accounts API
Checks database connectivity and API endpoints
"""

import requests
import json
import sys

# Configuration
BASE_URL = "http://127.0.0.1:5000"
SUPER_ADMIN_URL = "http://127.0.0.1:5000/super-admin"

print("=" * 70)
print("REPORTED ACCOUNTS API TEST SUITE")
print("=" * 70)

# Test 1: Check if Flask app is running
print("\n[TEST 1] Checking if Flask app is running...")
try:
    response = requests.get(f"{BASE_URL}/", timeout=5)
    print(f"✓ Flask app is running (Status: {response.status_code})")
except requests.exceptions.ConnectionError:
    print("✗ Flask app is not running on port 5000")
    print("  Start the app with: python app.py")
    sys.exit(1)
except Exception as e:
    print(f"✗ Error: {str(e)}")
    sys.exit(1)

# Test 2: Check Supabase connectivity
print("\n[TEST 2] Checking Supabase connectivity...")
try:
    # This requires admin login, so we'll skip it for now
    # Instead, we'll check if the tables exist by making a direct request
    print("  (Skipping - requires authentication)")
except Exception as e:
    print(f"✗ Error: {str(e)}")

# Test 3: Check if reported_accounts table has data
print("\n[TEST 3] Checking Reported Accounts table...")
try:
    # Make a direct test to see if we can access the table
    from super_admin import get_db_connection
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Try to fetch data
    cursor.execute("SELECT COUNT(*) FROM reported_accounts")
    result = cursor.fetchone()
    count = result[0] if result else 0
    
    print(f"✓ Table exists with {count} records")
    
    if count == 0:
        print("  ⚠ Table is empty - no reports to display")
    
    conn.close()
except Exception as e:
    print(f"✗ Error accessing table: {str(e)}")
    print("  Table might not exist or database connection failed")

# Test 4: Test API endpoint (without authentication)
print("\n[TEST 4] Testing /api/reported-accounts endpoint...")
try:
    # Try to access the endpoint - it should fail due to authentication
    # But we can see what error we get
    response = requests.get(
        f"{SUPER_ADMIN_URL}/api/reported-accounts",
        headers={"Content-Type": "application/json"},
        timeout=10
    )
    
    print(f"  Status: {response.status_code}")
    
    if response.status_code == 302:  # Redirect to login
        print("✓ Endpoint exists (redirects to login - expected)")
    elif response.status_code == 200:
        data = response.json()
        print(f"✓ Endpoint returned data: {json.dumps(data, indent=2)}")
    else:
        print(f"Response: {response.text[:200]}")
        
except Exception as e:
    print(f"✗ Error: {str(e)}")

# Test 5: Check if required tables exist
print("\n[TEST 5] Verifying database tables...")
try:
    from super_admin import get_db_connection
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    tables_to_check = [
        'reported_accounts',
        'ban_account',
        'users'
    ]
    
    for table_name in tables_to_check:
        try:
            cursor.execute(f"SELECT 1 FROM {table_name} LIMIT 1")
            cursor.fetchone()
            print(f"  ✓ {table_name} table exists")
        except Exception as e:
            print(f"  ✗ {table_name} table error: {str(e)}")
    
    conn.close()
except Exception as e:
    print(f"✗ Error: {str(e)}")

# Test 6: Check sample data
print("\n[TEST 6] Checking for sample data...")
try:
    from super_admin import get_db_connection
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check users count
    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0] if cursor.fetchone() else 0
    
    # Check reported accounts count
    cursor.execute("SELECT COUNT(*) FROM reported_accounts")
    reports_count = cursor.fetchone()[0] if cursor.fetchone() else 0
    
    # Check bans count
    cursor.execute("SELECT COUNT(*) FROM ban_account")
    bans_count = cursor.fetchone()[0] if cursor.fetchone() else 0
    
    print(f"  Users: {users_count}")
    print(f"  Reported Accounts: {reports_count}")
    print(f"  Bans: {bans_count}")
    
    if reports_count == 0:
        print("\n  ⚠ No reported accounts in database!")
        print("  You need to create test reports first")
    
    conn.close()
except Exception as e:
    print(f"✗ Error: {str(e)}")

print("\n" + "=" * 70)
print("TEST COMPLETE")
print("=" * 70)
print("\nNext steps:")
print("1. Check browser console for detailed error messages")
print("2. Visit http://127.0.0.1:5000/super-admin/dashboard to test login")
print("3. Navigate to Reported Accounts page")
print("4. Check browser console (F12) for detailed logs")
print("=" * 70)
