import re

# Test the regex patterns
message_text = "Order #ORD-1778964761075-52 Floral Premium Classic Tie x 1 — ₹242.09 Total: ₹347.91 Status: Ready I have a question about this order."

# Pattern 1
pattern1 = r'\bORD[-#][A-Za-z0-9_-]+\b'
match1 = re.search(pattern1, str(message_text), re.IGNORECASE)

print(f"Message: {message_text[:80]}")
print(f"\nPattern 1: {pattern1}")
if match1:
    print(f"Match 1: {match1.group(0)}")
    raw_order_no = match1.group(0).strip().rstrip('.,;:!?)"]}')
    print(f"Raw order (stripped): {raw_order_no}")
    
    # Check if it starts with ORD
    if raw_order_no.upper().startswith(('ORD-', 'ORD#')):
        print("Starts with ORD-/ORD#: YES")
        
        # Apply the strip logic
        clean_order = re.sub(r'-\d+$', '', raw_order_no)
        print(f"After stripping seller ID: {clean_order}")
    else:
        print("Starts with ORD-/ORD#: NO")
else:
    print("No match with pattern 1")

print("\n" + "="*60)

# Test with old format
message_text2 = "Order #3_52 and some other text"
match2 = re.search(pattern1, str(message_text2), re.IGNORECASE)
print(f"\nMessage 2: {message_text2}")
print(f"Pattern 1 Match: {match2}")

if not match2:
    pattern2 = r'[Oo]rder\s*[#:*]?\s*(\d{1,3}_\d{1,3}|\d{1,3}(?=\D|$))'
    if not match2:
    pattern2 = r'[Oo]rder\s*[#:*]?\s*(\d+_\d+|\d+(?=\D|$))'
    match2 = re.search(pattern2, str(message_text2))
    print(f"Pattern 2: {pattern2}")
    if match2:
        print(f"Match 2: {match2.group(1)}")
    else:
        print("No match with pattern 2")
