import sys
import re
sys.path.insert(0, 'c:\\Users\\arian\\OneDrive\\Desktop\\project\\ecom_final-webby-main')

# Simulate the exact get_order_preview_from_text logic with the fixed regex
def test_order_detection():
    messages = [
        "Order #ORD-1778964761075-52 Floral Premium Classic Tie x 1 — ₹242.09 Total: ₹347.91 Status: Ready I have a question about this order.",
        "Order #3_52 Old format order",
        "Check order ORD-1776160569806",
        "Order #ORD#1778964761075-52 with hash format"
    ]
    
    for msg in messages:
        print(f"\n{'='*70}")
        print(f"Message: {msg}")
        print(f"{'='*70}")
        
        # CORRECTED PATTERN - requires hyphen/hash after ORD
        order_match = re.search(r'\b(ORD[-#][A-Za-z0-9_-]+)\b', str(msg), re.IGNORECASE)
        
        if not order_match:
            # Try numeric format (allow long digit sequences)
            order_match = re.search(r'[Oo]rder\s*[#:*]?\s*(\d+_\d+|\d+(?=\D|$))', str(msg))
            if order_match:
                print(f"✓ NUMERIC PATTERN matched: {order_match.group(1)}")
            else:
                print("✗ NO MATCH")
        else:
            raw_order_no = order_match.group(1).strip().rstrip('.,;:!?)"]}')
            print(f"✓ ORD PATTERN matched: {raw_order_no}")
            
            # Check seller ID stripping
            if raw_order_no.upper().startswith(('ORD-', 'ORD#')):
                clean_order = re.sub(r'-\d+$', '', raw_order_no)
                if clean_order != raw_order_no:
                    print(f"  → After stripping seller ID: {clean_order}")
                else:
                    print(f"  → No seller ID suffix to strip")

if __name__ == '__main__':
    test_order_detection()
