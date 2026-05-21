# 💼 Super Admin Commission Logic

## 🎯 Overview

The platform earns a **5% commission** on all completed sales.

---

## 📊 Commission Rate

```python
COMMISSION_RATE = 5.0  # 5% of sale amount
```

**Location:** `super_admin.py` line ~2268

---

## 💰 How It Works

### Basic Formula:
```
Commission = Sale Amount × 5%
```

### Example Calculations:

**Sale 1:**
```
Product: T-Shirt
Price: ₱500
Quantity: 2
Sale Amount: ₱1,000
Commission: ₱1,000 × 5% = ₱50
```

**Sale 2:**
```
Product: Shoes
Price: ₱2,000
Quantity: 1
Sale Amount: ₱2,000
Commission: ₱2,000 × 5% = ₱100
```

**Total:**
```
Total Sales: ₱3,000
Total Commission: ₱150
```

---

## 🔄 When Commission is Earned

### Status Flow:
```
pending → ready → in_transit → delivered → completed
                                              ↑
                                    Commission earned here!
```

### Key Point:
- ✅ Commission is earned ONLY when order status = **'completed'**
- ❌ NOT earned on: pending, ready, in_transit, delivered, cancelled

### Why "completed"?
- Buyer confirmed receipt
- Payment verified
- No refund/return issues
- Transaction finalized

---

## 🗄️ Database Tables

### customer_order_items
```sql
SELECT 
    id,
    order_id,
    product_id,
    seller_id,
    qty,
    price,
    status,  -- Must be 'completed'
    created_at
FROM customer_order_items
WHERE status = 'completed';
```

### commission_withdrawals
```sql
CREATE TABLE commission_withdrawals (
    withdrawal_id INT PRIMARY KEY,
    year INT,
    month INT,
    total_commission DECIMAL(10,2),
    withdrawal_amount DECIMAL(10,2),
    notes TEXT,
    withdrawn_at TIMESTAMP
);
```

---

## 💻 Code Implementation

### Calculate Commission:
```python
# Get completed order items
order_items = supabase
    .table('customer_order_items')
    .select('*')
    .eq('status', 'completed')
    .execute()

# Calculate commission for each item
total_sales = 0.0
total_commission = 0.0

for item in order_items:
    qty = int(item['qty'])
    price = float(item['price'])
    
    sale_amount = qty * price
    commission = sale_amount * (COMMISSION_RATE / 100.0)
    
    total_sales += sale_amount
    total_commission += commission

# Result
print(f"Total Sales: ₱{total_sales:,.2f}")
print(f"Total Commission (5%): ₱{total_commission:,.2f}")
```

---

## 📈 Commission Breakdown

### Per Transaction:
```json
{
  "transaction_id": 123,
  "order_no": "ORD-2024-001",
  "buyer": "Juan Dela Cruz",
  "seller": "Fashion Store",
  "product": "T-Shirt",
  "qty": 2,
  "price": 500.00,
  "sale_amount": 1000.00,
  "commission": 50.00,
  "status": "earned"
}
```

### Monthly Summary:
```json
{
  "year": 2024,
  "month": 4,
  "month_name": "April",
  "rate": 5.0,
  "total_orders": 150,
  "total_items": 320,
  "monthly_total_sales": 125000.00,
  "monthly_total_commission": 6250.00
}
```

---

## 🏦 Commission Balance

### Formula:
```
Balance = Total Earned - Total Withdrawn
```

### Example:
```
Total Earned (All Time): ₱50,000
Total Withdrawn: ₱30,000
Current Balance: ₱20,000
```

### API Endpoint:
```
GET /api/commissions/balance
```

**Response:**
```json
{
  "total_earned": 50000.00,
  "total_withdrawn": 30000.00,
  "balance": 20000.00
}
```

---

## 📊 Super Admin Dashboard

### Commission Page Features:

1. **Overview Card**
   - Total Sales
   - Total Commission (5%)
   - Commission Rate

2. **Transaction List**
   - Order Number
   - Date
   - Buyer
   - Seller
   - Product
   - Quantity
   - Price
   - Sale Amount
   - Commission

3. **Monthly View**
   - Filter by Year/Month
   - Monthly totals
   - Print report

4. **Withdrawal History**
   - Date withdrawn
   - Amount
   - Notes

---

## 💸 Withdrawal Process

### Step 1: View Balance
```
Current Balance: ₱20,000
```

### Step 2: Record Withdrawal
```sql
INSERT INTO commission_withdrawals 
(year, month, total_commission, withdrawal_amount, notes, withdrawn_at)
VALUES 
(2024, 4, 6250.00, 6250.00, 'April 2024 withdrawal', NOW());
```

### Step 3: Update Balance
```
Previous Balance: ₱20,000
Withdrawn: ₱6,250
New Balance: ₱13,750
```

---

## 📱 API Endpoints

### 1. Get All Commissions
```
GET /api/commissions
```

**Response:**
```json
{
  "rate": 5.0,
  "items": [...],
  "total_sales": 125000.00,
  "total_commission": 6250.00
}
```

### 2. Get Monthly Commissions
```
GET /api/commissions/monthly?year=2024&month=4
```

**Response:**
```json
{
  "year": 2024,
  "month": 4,
  "month_name": "April",
  "rate": 5.0,
  "records": [...],
  "monthly_total_sales": 125000.00,
  "monthly_total_commission": 6250.00,
  "total_orders": 150,
  "total_items": 320
}
```

### 3. Get Commission Balance
```
GET /api/commissions/balance
```

**Response:**
```json
{
  "total_earned": 50000.00,
  "total_withdrawn": 30000.00,
  "balance": 20000.00
}
```

---

## 🧮 Example Scenarios

### Scenario 1: Single Order
```
Order #1001
- Product A: ₱500 × 2 = ₱1,000
- Product B: ₱300 × 1 = ₱300
- Product C: ₱200 × 3 = ₱600

Subtotal: ₱1,900
Shipping: ₱50
Total: ₱1,950

Commission (5% of subtotal): ₱1,900 × 5% = ₱95
```

**Note:** Commission is calculated on SUBTOTAL (product prices), NOT including shipping.

### Scenario 2: Multiple Sellers
```
Order #1002
Seller A:
- Product X: ₱1,000 × 1 = ₱1,000
- Commission: ₱50

Seller B:
- Product Y: ₱500 × 2 = ₱1,000
- Commission: ₱50

Total Commission: ₱100
```

### Scenario 3: Monthly Total
```
April 2024:
- 150 completed orders
- 320 items sold
- Total sales: ₱125,000
- Commission: ₱6,250

May 2024:
- 200 completed orders
- 450 items sold
- Total sales: ₱180,000
- Commission: ₱9,000

Total Earned (2 months): ₱15,250
```

---

## 💡 Important Notes

### 1. Commission is Per Item
```python
# Each item in order gets 5% commission
for item in order_items:
    commission = (item.qty × item.price) × 5%
```

### 2. Only Completed Orders
```python
# Must have status = 'completed'
WHERE status = 'completed'
```

### 3. Shipping NOT Included
```python
# Commission on product price only
commission = product_price × qty × 5%
# NOT: (product_price + shipping) × 5%
```

### 4. Cancelled Orders = No Commission
```python
# Cancelled orders don't earn commission
WHERE status != 'cancelled'
```

---

## 🔧 Configuration

### To Change Commission Rate:

**File:** `super_admin.py`

**Search for:**
```python
COMMISSION_RATE = 5.0
```

**Change to:**
```python
COMMISSION_RATE = 7.5  # New rate: 7.5%
```

**Update in multiple places:**
- Line ~2268: `/api/commissions`
- Line ~2414: `/api/commissions/monthly`
- Line ~2587: `/api/commissions/balance`

---

## 📊 Reports

### Daily Report:
```sql
SELECT 
    DATE(created_at) as date,
    COUNT(*) as transactions,
    SUM(qty * price) as sales,
    SUM(qty * price * 0.05) as commission
FROM customer_order_items
WHERE status = 'completed'
  AND DATE(created_at) = CURDATE()
GROUP BY DATE(created_at);
```

### Monthly Report:
```sql
SELECT 
    YEAR(created_at) as year,
    MONTH(created_at) as month,
    COUNT(*) as transactions,
    SUM(qty * price) as sales,
    SUM(qty * price * 0.05) as commission
FROM customer_order_items
WHERE status = 'completed'
  AND YEAR(created_at) = 2024
  AND MONTH(created_at) = 4
GROUP BY YEAR(created_at), MONTH(created_at);
```

### Top Sellers (by commission generated):
```sql
SELECT 
    u.store_name,
    COUNT(*) as items_sold,
    SUM(coi.qty * coi.price) as total_sales,
    SUM(coi.qty * coi.price * 0.05) as commission_generated
FROM customer_order_items coi
JOIN users u ON u.id = coi.seller_id
WHERE coi.status = 'completed'
GROUP BY u.store_name
ORDER BY commission_generated DESC
LIMIT 10;
```

---

## 🎯 Summary

### Commission System:
- ✅ **Rate:** 5% of sale amount
- ✅ **Earned:** Only on completed orders
- ✅ **Calculated:** Per item (qty × price × 5%)
- ✅ **Excludes:** Shipping fees
- ✅ **Tracked:** In commission_withdrawals table

### Formula:
```
Commission = (Product Price × Quantity) × 5%
```

### Example:
```
Product: ₱1,000
Quantity: 3
Sale Amount: ₱3,000
Commission: ₱150 (5%)

Seller receives: ₱2,850 (95%)
Platform receives: ₱150 (5%)
```

---

**Last Updated:** April 14, 2026
