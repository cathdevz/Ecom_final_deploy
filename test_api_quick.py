#!/usr/bin/env python3
"""
Quick test to verify reported accounts API works
"""
import requests
import json

# Test without auth first
url = "http://127.0.0.1:5000/super-admin/api/reported-accounts"

print("Testing reported accounts API...")
print(f"URL: {url}\n")

try:
    response = requests.get(url, timeout=5)
    print(f"Status Code: {response.status_code}")
    print(f"Response Type: {response.headers.get('Content-Type', 'unknown')}\n")
    
    if response.status_code == 401:
        data = response.json()
        print("✓ API returned JSON for unauthenticated request (401)")
        print(f"Response: {json.dumps(data, indent=2)}")
    elif response.status_code == 302:
        print("✗ API returned a redirect (302) instead of JSON")
        print(f"Location: {response.headers.get('Location', 'unknown')}")
    else:
        print(f"API returned status {response.status_code}")
        try:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
        except:
            print(f"Response (not JSON): {response.text[:200]}")
            
except requests.exceptions.ConnectionError:
    print("✗ Connection refused - Flask is not running on port 5000")
except requests.exceptions.Timeout:
    print("✗ Connection timeout - Flask may be hanging")
except Exception as e:
    print(f"✗ Error: {str(e)}")
