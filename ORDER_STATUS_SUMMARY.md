# 📋 Order Status System - Complete Summary

## 🎯 All Valid Status Values (5 ONLY)

```
1. pending      - Order placed, waiting for seller
2. ready        - Seller marked ready for pickup
3. in_transit   - Rider accepted & delivering
4. delivered    - Rider delivered to customer
5. completed    - Payment confirmed, order done
6. cancelled    - Order cancelled
```

**NOTE:** No separate "accepted" status! When rider accepts = automatically "in_transit"

---

## 🔄 Complete Order Flow

```
BUYER → SELLER → RIDER → BUYER → SYSTEM

1. pending
   ↓ (Buyer places order)
   
2. ready
   ↓ (Seller clicks "Mark All Ready")
   
3. in_transit
   ↓ (Rider clicks "Accept Order" - goes straight to in_transit!)
   
4. delivered
   ↓ (Rider clicks "Mark Delivered")
   
5. completed
   ↓ (System confirms payment)
   
   OR
   
   cancelled
   (Can happen at any stage)
```

---

## 📊 Status by User Role

### 👤 BUYER View
- **Ongoing** - pending, ready, in_transit, delivered
- **Completed** - completed
- **Cancelled** - cancelled

### 🏪 SELLER View
- **Pending** - pending
- **Ready for Pickup** - ready
- **In Transit** - in_transit (rider accepted & delivering)
- **Delivered** - delivered
- **Completed** - completed
- **Cancelled** - cancelled

### 🚴 RIDER View
- **Available Orders** - ready (no rider assigned)
- **In Transit** - in_transit (rider accepted)
- **Delivered** - delivered
- **Completed** - completed

---

## 🗄️ Database Tables

### customer_orders
```sql
id, order_no, status, buyer_id, rider_id, rider_name, rider_phone, 
created_at, updated_at, ...
```

### customer_order_items
```sql
id, order_id, product_id, status, seller_id, rider_id, qty, price, ...
```

**IMPORTANT:** Both tables must have the SAME status value!

---

## 🎨 Status Display

### Colors
```
pending     → Gray
ready       → Blue
accepted    → Green (but shows as "In Transit")
in_transit  → Purple
delivered   → Teal
completed   → Green
cancelled   → Red
```

### Labels
```
pending     → "Pending"
ready       → "Ready for Pickup"
accepted    → "In Transit" (grouped with in_transit)
in_transit  → "In Transit"
delivered   → "Delivered"
completed   → "Completed"
cancelled   → "Cancelled"
```

---

## 🔧 What Happens at Each Stage

### 1️⃣ PENDING
**Who:** Buyer just placed order
**Database:**
- `customer_orders.status` = 'pending'
- `customer_order_items.status` = 'pending'
**Visible to:**
- Buyer: "Ongoing" tab
- Seller: "Pending" tab
**Actions:**
- Seller can mark as ready
- Buyer/Seller can cancel

---

### 2️⃣ READY
**Who:** Seller marked items ready
**Database:**
- `customer_orders.status` = 'ready' ✅
- `customer_order_items.status` = 'ready' ✅
**Visible to:**
- Buyer: "Ongoing" tab
- Seller: "Ready for Pickup" tab
- Rider: "Available Orders" tab ✅
**Actions:**
- Rider can accept
- Seller can cancel

---

### 3️⃣ ACCEPTED
**Who:** Rider accepted the order
**Database:**
- `customer_orders.status` = 'accepted' ✅
- `customer_order_items.status` = 'accepted' ✅
- `customer_orders.rider_id` = rider's ID ✅
- `customer_orders.rider_name` = rider's name ✅
- `customer_orders.rider_phone` = rider's phone ✅
**Visible to:**
- Buyer: "Ongoing" tab
- Seller: "In Transit" tab ✨ (shows as "In Transit")
- Rider: "Accepted" tab
**Actions:**
- Rider can mark picked up
- Rider can cancel

---

### 4️⃣ IN_TRANSIT
**Who:** Rider picked up from seller
**Database:**
- `customer_orders.status` = 'in_transit' ✅
- `customer_order_items.status` = 'in_transit' ✅
**Visible to:**
- Buyer: "Ongoing" tab
- Seller: "In Transit" tab
- Rider: "In Transit" tab
**Actions:**
- Rider can mark delivered
- Rider can cancel

---

### 5️⃣ DELIVERED
**Who:** Rider delivered to buyer
**Database:**
- `customer_orders.status` = 'delivered' ✅
- `customer_order_items.status` = 'delivered' ✅
**Visible to:**
- Buyer: "Ongoing" tab (waiting for confirmation)
- Seller: "Delivered" tab
- Rider: "Delivered" tab
**Actions:**
- System marks as completed
- Buyer can report issue

---

### 6️⃣ COMPLETED
**Who:** System confirmed payment
**Database:**
- `customer_orders.status` = 'completed'
- `customer_order_items.status` = 'completed'
**Visible to:**
- Buyer: "Completed" tab
- Seller: "Completed" tab
- Rider: "Completed" tab
**Actions:**
- None (final state)

---

### 7️⃣ CANCELLED
**Who:** Buyer, Seller, or Rider cancelled
**Database:**
- `customer_orders.status` = 'cancelled'
- `customer_order_items.status` = 'cancelled'
**Visible to:**
- Buyer: "Cancelled" tab
- Seller: "Cancelled" tab
- Rider: (removed from active tabs)
**Actions:**
- None (final state)

---

## 🔑 Key Points

### ✅ ALWAYS Update Both Tables
```python
# ❌ WRONG - Only updates items
UPDATE customer_order_items SET status = 'ready' WHERE order_id = 1

# ✅ CORRECT - Updates both
UPDATE customer_order_items SET status = 'ready' WHERE order_id = 1
UPDATE customer_orders SET status = 'ready' WHERE id = 1
```

### ✅ "In Transit" Tab Shows 2 Statuses
```python
# Seller's "In Transit" tab includes:
- 'accepted'   (rider accepted, on the way to pick up)
- 'in_transit' (rider picked up, delivering)
```

### ✅ Status Naming
```
Use: 'in_transit' (underscore)
NOT: 'picked-up', 'in-transit', 'ongoing'
```

### ✅ Rider Info Saved on Accept
```python
customer_orders.rider_id = rider's ID
customer_orders.rider_name = rider's name
customer_orders.rider_phone = rider's phone
```

---

## 🧪 Quick Test

### Test 1: Check Current Status
```sql
SELECT 
    co.id,
    co.order_no,
    co.status AS order_status,
    coi.status AS item_status
FROM customer_orders co
JOIN customer_order_items coi ON co.id = coi.order_id
ORDER BY co.id DESC
LIMIT 10;
```

### Test 2: Find Mismatches
```sql
SELECT 
    co.id,
    co.status AS order_status,
    coi.status AS item_status
FROM customer_orders co
JOIN customer_order_items coi ON co.id = coi.order_id
WHERE co.status != coi.status;
```

### Test 3: Count by Status
```sql
-- Orders
SELECT status, COUNT(*) as count
FROM customer_orders
GROUP BY status;

-- Items
SELECT status, COUNT(*) as count
FROM customer_order_items
GROUP BY status;
```

---

## 📱 API Endpoints

### Seller
- `GET /api/seller/orders?status=pending`
- `GET /api/seller/orders?status=ready`
- `GET /api/seller/orders?status=in-transit` (includes 'accepted' & 'in_transit')
- `GET /api/seller/orders?status=delivered`
- `GET /api/seller/orders?status=completed`
- `POST /api/seller/orders/ready-bulk` (mark as ready)

### Rider
- `GET /api/rider/orders?status=available` (ready orders)
- `GET /api/rider/orders?status=accepted`
- `GET /api/rider/orders?status=in-transit`
- `GET /api/rider/orders?status=delivered`
- `POST /api/rider/orders/accept-bulk` (accept order)
- `POST /api/rider/orders/pickup-bulk` (mark picked up)
- `POST /api/rider/orders/deliver-bulk` (mark delivered)

---

## 🎯 Status Constants (app.py)

```python
VALID_ORDER_STATUSES = [
    'pending', 
    'ready', 
    'accepted', 
    'in_transit', 
    'delivered', 
    'completed', 
    'cancelled'
]

STATUS_LABELS = {
    'pending': 'Pending',
    'ready': 'Ready for Pickup',
    'accepted': 'Accepted by Rider',
    'in_transit': 'In Transit',
    'delivered': 'Delivered',
    'completed': 'Completed',
    'cancelled': 'Cancelled',
}

STATUS_COLORS = {
    'pending': 'gray',
    'ready': 'blue',
    'accepted': 'green',
    'in_transit': 'purple',
    'delivered': 'teal',
    'completed': 'success',
    'cancelled': 'red',
}
```

---

## 🚨 Common Mistakes

### ❌ Mistake 1: Only updating one table
```python
# WRONG
UPDATE customer_order_items SET status = 'ready'
```

### ❌ Mistake 2: Wrong status name
```python
# WRONG
status = 'picked-up'  # Old name
status = 'ongoing'    # Wrong name

# CORRECT
status = 'in_transit'
```

### ❌ Mistake 3: Not including 'accepted' in "In Transit"
```python
# WRONG
if status == "in-transit":
    query = query.eq('status', 'in_transit')

# CORRECT
if status == "in-transit":
    query = query.in_('status', ['accepted', 'in_transit'])
```

### ❌ Mistake 4: Not saving rider info
```python
# WRONG - Only updates status
UPDATE customer_orders SET status = 'accepted'

# CORRECT - Also saves rider info
UPDATE customer_orders 
SET status = 'accepted', 
    rider_id = %s, 
    rider_name = %s, 
    rider_phone = %s
```

---

## 📞 Need Help?

Check these files:
- `ORDER_STATUS_FIXES_APPLIED.md` - What was fixed
- `DEBUG_IN_TRANSIT_TAB.md` - Debug guide
- `app.py` - Backend code (search for "VALID_ORDER_STATUSES")
- `js_file/seller_orders.js` - Frontend code

---

**Last Updated:** April 14, 2026
