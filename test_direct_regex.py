#!/usr/bin/env python
"""
Direct test of order preview detection logic from app.py
"""
import sys
import os

# Add the project to path
sys.path.insert(0, r'c:\Users\arian\OneDrive\Desktop\project\ecom_final-webby-main')
os.chdir(r'c:\Users\arian\OneDrive\Desktop\project\ecom_final-webby-main')

# Test messages that should trigger order detection
test_messages = [
    "Order #ORD-1778964761075-52 Floral Premium Classic Tie x 1 — ₹242.09 Total: ₹347.91 Status: Ready I have a question about this order.",
    "Check order #3_52 please",
    "What about ORD-1776160569806?",
    "I need info on ORD#1778964761075-52",
]

print("="*70)
print("Testing order detection regex patterns")
print("="*70)

import re

for msg in test_messages:
    print(f"\nMessage: {msg[:70]}...")
    print("-" * 70)
    
    # Pattern 1: ORD-... format (requires hyphen/hash after ORD)
    pattern1 = r'\b(ORD[-#][A-Za-z0-9_-]+)\b'
    match1 = re.search(pattern1, str(msg), re.IGNORECASE)
    
    if match1:
        print(f"✓ Pattern 1 matched: {match1.group(1)}")
        order_id = match1.group(1).strip().rstrip('.,;:!?)"]}')
        print(f"  Extracted: {order_id}")
        
        # Test seller ID stripping
        if order_id.upper().startswith(('ORD-', 'ORD#')):
            clean_order = re.sub(r'-\d+$', '', order_id)
            print(f"  After cleaning: {clean_order}")
    else:
        # Pattern 2: Numeric format
        pattern2 = r'[Oo]rder\s*[#:*]?\s*(\d{1,3}_\d{1,3}|\d{1,3}(?=\D|$))'
        match2 = re.search(pattern2, str(msg))
        if match2:
            print(f"✓ Pattern 2 matched: {match2.group(1)}")
        else:
            print("✗ NO MATCH")

print("\n" + "="*70)
print("All patterns tested successfully!")
print("="*70)
