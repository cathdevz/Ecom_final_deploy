# 🔍 Debug Guide - Status Display Issue

## 📋 Issue
Status is not updating from database - still showing "In Transit" instead of "Delivered"

## 🧪 How to Debug

### Step 1: Check Browser Console
1. Open web browser
2. Press F12 to open Developer Tools
3. Go to "Console" tab
4. Refresh the page
5. Look for these debug messages:

```
[buyer-ongoing] Order status from API: delivered
[buyer-ongoing] Mapped status: Delivered from orderStatus: delivered
```

### Step 2: Verify API Response
1. Open Developer Tools (F12)
2. Go to "Network" tab
3. Refresh page
4. Look for request to `/api/buyer/orders/ongoing`
5. Click on it and check "Response" tab
6. Look for `"status"` field in the response

**Expected Response:**
```json
[
  {
    "order_id": 123,
    "order_no": "ORD-001",
    "status": "delivered",
    "items": [...]
  }
]
```

### Step 3: Check Database Directly
```sql
-- Check if order status is actually 'delivered' in database
SELECT 
  id,
  order_no,
  status,
  updated_at
FROM customer_orders
WHERE id = <order_id>
ORDER BY id DESC
LIMIT 1;
```

**Expected Result:**
```
id    | order_no | status    | updated_at
------|----------|-----------|-------------------
123   | ORD-001  | delivered | 2026-05-20 22:58:17
```

---

## 🔧 Troubleshooting

### Issue 1: Console shows `status: null` or `status: undefined`

**Cause:** API is not returning status field

**Solution:**
1. Check if `/api/buyer/orders/ongoing` endpoint is returning status
2. Verify `fetch_buyer_ongoing_orders()` function includes status
3. Check line 3618 in app.py - should have `"status": order.get('status')`

### Issue 2: Console shows `status: in_transit` but should be `delivered`

**Cause:** Database has wrong status value

**Solution:**
1. Check database - order status might not have been updated
2. Verify rider deliver endpoint updated the order status
3. Check if there's a sync issue between tables

### Issue 3: Console shows correct status but display still wrong

**Cause:** Status mapping logic might be wrong

**Solution:**
1. Check the status mapping in JavaScript
2. Verify the if/else conditions
3. Check for typos in status values

---

## 📊 Debug Checklist

- [ ] Browser console shows correct status from API
- [ ] Network tab shows status in API response
- [ ] Database shows correct status value
- [ ] Status mapping logic is correct
- [ ] Display shows correct status badge

---

## 🔑 Key Debug Points

### In Browser Console:
```javascript
// Check what status is being received
console.log('Order status:', order.status);

// Check what status is being mapped to
console.log('Display status:', sellerStatus);

// Check the API response
fetch('/api/buyer/orders/ongoing')
  .then(r => r.json())
  .then(data => console.log('API Response:', data));
```

### In Database:
```sql
-- Check order status
SELECT status FROM customer_orders WHERE id = <order_id>;

-- Check item status
SELECT status FROM customer_order_items WHERE order_id = <order_id>;

-- Check if they match
SELECT 
  co.status AS order_status,
  coi.status AS item_status
FROM customer_orders co
JOIN customer_order_items coi ON co.id = coi.order_id
WHERE co.id = <order_id>;
```

---

## 📝 Debug Log Format

When reporting issues, include:

1. **Browser Console Output:**
   ```
   [buyer-ongoing] Order status from API: ???
   [buyer-ongoing] Mapped status: ??? from orderStatus: ???
   ```

2. **Network Response:**
   ```json
   {
     "order_id": ???,
     "status": ???
   }
   ```

3. **Database Query Result:**
   ```
   order_status: ???
   item_status: ???
   ```

4. **Expected vs Actual:**
   - Expected: Delivered
   - Actual: In Transit

---

## ✅ Verification Steps

### After Deploying Fix:

1. **Clear Cache**
   - Ctrl+Shift+Delete (Windows)
   - Cmd+Shift+Delete (Mac)
   - Select "All time"
   - Clear cache

2. **Hard Refresh**
   - Ctrl+F5 (Windows)
   - Cmd+Shift+R (Mac)

3. **Test Flow**
   - Mobile: Mark order as delivered
   - Web: Refresh page
   - Check console for debug messages
   - Verify status displays correctly

4. **Check Results**
   - [ ] Console shows correct status
   - [ ] API response includes status
   - [ ] Database has correct status
   - [ ] Display shows "Delivered"

---

## 🚨 Common Issues

### Issue: "Status is not defined"
- Check if `order.status` exists in API response
- Verify API endpoint is returning status field

### Issue: "Status shows as null"
- Check database - order might not have status set
- Verify order was created with status field

### Issue: "Status shows as empty string"
- Check if status value is empty in database
- Verify rider deliver endpoint set status correctly

### Issue: "Status shows wrong value"
- Check status mapping logic
- Verify status values match database values
- Check for case sensitivity issues

---

## 📞 Getting Help

If status is still not displaying correctly:

1. **Collect Debug Info:**
   - Browser console output
   - Network response
   - Database query result
   - Expected vs actual status

2. **Check Documentation:**
   - `WEB_BUYER_STATUS_DISPLAY_FIX.md`
   - `TECHNICAL_EXPLANATION.md`
   - `ORDER_STATUS_SUMMARY.md`

3. **Contact Support:**
   - Include all debug info
   - Include steps to reproduce
   - Include expected vs actual behavior

---

**Last Updated:** May 20, 2026
**Status:** ✅ DEBUG GUIDE READY
