# 💰 Shipping Fee Logic Explanation

## 🎯 Current System

### Basic Rule:
```
Shipping Fee = ₱50 per unique seller
```

---

## 📊 How It Works

### Example 1: Single Seller
```
Cart:
- Product A from Seller 1 (₱100)
- Product B from Seller 1 (₱200)
- Product C from Seller 1 (₱150)

Subtotal: ₱450
Shipping: ₱50 (1 seller × ₱50)
Total: ₱500
```

### Example 2: Multiple Sellers
```
Cart:
- Product A from Seller 1 (₱100)
- Product B from Seller 2 (₱200)
- Product C from Seller 3 (₱150)

Subtotal: ₱450
Shipping: ₱150 (3 sellers × ₱50)
Total: ₱600
```

### Example 3: Mixed Sellers
```
Cart:
- Product A from Seller 1 (₱100)
- Product B from Seller 1 (₱200)
- Product C from Seller 2 (₱150)
- Product D from Seller 2 (₱300)

Subtotal: ₱750
Shipping: ₱100 (2 sellers × ₱50)
Total: ₱850
```

---

## 💻 Code Implementation

### Location: `app.py` (multiple places)

### Calculation Logic:
```python
# Calculate shipping: ₱50 per unique seller
unique_sellers = set()
for item in items:
    seller_id = item.get("seller_id", 0)
    unique_sellers.add(seller_id)

shipping = len(unique_sellers) * 50.0  # ₱50 per seller
```

### With Promo Code:
```python
code = ((session.get("promo") or {}).get("code") or "").upper()

if code == "SAVE10":
    discount = round(subtotal * 0.10, 2)  # 10% off
elif code == "FREESHIP":
    shipping = 0.0  # Free shipping promo overrides
```

---

## 🗄️ Database Storage

### customer_orders table:
```sql
CREATE TABLE customer_orders (
    id INT PRIMARY KEY,
    order_no VARCHAR(50),
    buyer_id INT,
    seller_id INT,  -- NOT USED (legacy column)
    subtotal DECIMAL(10,2),
    shipping DECIMAL(10,2),  -- ₱50 per seller
    discount DECIMAL(10,2),
    total DECIMAL(10,2),
    ...
);
```

**IMPORTANT:** 
- `shipping` column stores the TOTAL shipping fee for the entire order
- NOT per-seller shipping fee
- Calculated as: `number_of_sellers × 50`

---

## 🔄 Order Creation Flow

### Step 1: Group Items by Seller
```python
items_by_seller = {}
for item in items:
    seller_id = item.get("seller_id")
    if seller_id not in items_by_seller:
        items_by_seller[seller_id] = []
    items_by_seller[seller_id].append(item)
```

### Step 2: Calculate Total Shipping
```python
total_shipping = len(items_by_seller) * 50.0

# Apply promo if exists
if code == "FREESHIP":
    total_shipping = 0.0
```

### Step 3: Create Separate Orders per Seller
```python
for seller_id, seller_items in items_by_seller.items():
    seller_subtotal = sum(item["line_total"] for item in seller_items)
    seller_shipping = 50.0 if code != "FREESHIP" else 0.0
    seller_total = seller_subtotal + seller_shipping - discount
    
    # Insert order for this seller
    cursor.execute("""
        INSERT INTO customer_orders 
        (order_no, buyer_id, subtotal, shipping, discount, total, ...)
        VALUES (%s, %s, %s, %s, %s, %s, ...)
    """, (order_no, buyer_id, seller_subtotal, seller_shipping, discount, seller_total))
```

---

## 🚚 Rider Perspective

### Rider sees:
- Each order has its own shipping fee (₱50)
- Rider delivers to ONE buyer address
- May pick up from MULTIPLE sellers

### Example:
```
Order #1001 (Seller A → Buyer)
- Items: Product A, Product B
- Shipping: ₱50
- Rider picks up from Seller A

Order #1002 (Seller B → Buyer)
- Items: Product C
- Shipping: ₱50
- Rider picks up from Seller B

Total rider earnings: ₱100 (₱50 × 2 orders)
```

---

## 💡 Why ₱50 per Seller?

### Reasoning:
1. **Fair to Rider** - Each pickup location = extra work
2. **Fair to Buyer** - Pay for actual delivery complexity
3. **Simple** - Easy to understand and calculate

### Alternative Models (NOT USED):
- ❌ Flat ₱50 per order (unfair if multiple sellers)
- ❌ Distance-based (complex to calculate)
- ❌ Weight-based (requires product weight data)
- ❌ Free shipping (not sustainable)

---

## 🎁 Promo Codes

### SAVE10
- 10% discount on subtotal
- Shipping still applies

### FREESHIP
- Free shipping (₱0)
- No discount on items

### Example with SAVE10:
```
Subtotal: ₱1000
Discount: ₱100 (10%)
Shipping: ₱100 (2 sellers)
Total: ₱1000
```

### Example with FREESHIP:
```
Subtotal: ₱1000
Discount: ₱0
Shipping: ₱0 (free!)
Total: ₱1000
```

---

## 📱 Mobile App Implementation

### Checkout Screen:
```dart
// Calculate shipping
Set<int> uniqueSellers = {};
for (var item in cartItems) {
  uniqueSellers.add(item.sellerId);
}

double shippingFee = uniqueSellers.length * 50.0;

// Apply promo
if (promoCode == 'FREESHIP') {
  shippingFee = 0.0;
}

double total = subtotal - discount + shippingFee;
```

### Display:
```
Subtotal:     ₱450.00
Discount:     -₱45.00
Shipping:     ₱100.00 (2 sellers)
─────────────────────
Total:        ₱505.00
```

---

## 🔧 Configuration

### To Change Shipping Fee:

**File:** `app.py`

**Search for:**
```python
shipping = len(unique_sellers) * 50.0
```

**Change to:**
```python
SHIPPING_FEE_PER_SELLER = 75.0  # New fee
shipping = len(unique_sellers) * SHIPPING_FEE_PER_SELLER
```

**Update in multiple places:**
- Line ~11082: Checkout GET
- Line ~11738: Checkout preview
- Line ~11985: Checkout POST
- Line ~12092: Order creation
- Line ~12299: Another checkout
- Line ~12511: Another checkout
- Line ~14805: Buyer orders
- Line ~14909: Buyer orders

---

## 🚨 Common Issues

### Issue 1: Wrong Shipping Calculation
**Problem:** Shipping shows ₱50 but should be ₱100 (2 sellers)

**Cause:** Not counting unique sellers correctly

**Fix:** Ensure `seller_id` is properly set for all items

### Issue 2: Shipping Not Saved to Database
**Problem:** Order created but shipping = 0

**Cause:** Not passing shipping value to INSERT query

**Fix:** Check INSERT statement includes `shipping` column

### Issue 3: Promo Not Applied
**Problem:** FREESHIP code entered but still charging shipping

**Cause:** Promo code check happens AFTER shipping calculation

**Fix:** Ensure promo check happens and overrides shipping

---

## 📊 Database Queries

### Check Shipping Fees:
```sql
-- See all orders with shipping fees
SELECT 
    id,
    order_no,
    subtotal,
    shipping,
    total
FROM customer_orders
ORDER BY id DESC
LIMIT 20;
```

### Count Orders by Shipping Fee:
```sql
-- How many orders per shipping amount
SELECT 
    shipping,
    COUNT(*) as order_count
FROM customer_orders
GROUP BY shipping
ORDER BY shipping;
```

### Find Multi-Seller Orders:
```sql
-- Orders with ₱100+ shipping (2+ sellers)
SELECT 
    co.id,
    co.order_no,
    co.shipping,
    COUNT(DISTINCT coi.seller_id) as seller_count
FROM customer_orders co
JOIN customer_order_items coi ON co.id = coi.order_id
GROUP BY co.id, co.order_no, co.shipping
HAVING COUNT(DISTINCT coi.seller_id) > 1
ORDER BY co.id DESC;
```

---

## 🎯 Summary

### Current System:
- ✅ ₱50 per unique seller
- ✅ Calculated at checkout
- ✅ Stored in `customer_orders.shipping`
- ✅ Can be overridden by FREESHIP promo
- ✅ Each seller gets separate order with ₱50 shipping

### Formula:
```
Shipping Fee = Number of Unique Sellers × ₱50
```

### Example Scenarios:
| Sellers | Shipping Fee |
|---------|-------------|
| 1       | ₱50         |
| 2       | ₱100        |
| 3       | ₱150        |
| 4       | ₱200        |
| 5       | ₱250        |

---

**Last Updated:** April 14, 2026
