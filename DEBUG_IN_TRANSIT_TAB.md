# Debug Guide: In Transit Tab Not Showing Accepted Orders

## Issue
Orders with 'accepted' status are not appearing in the "In Transit" tab.

## What We Fixed

### 1. Backend API Filter (app.py)
Updated both `/api/seller/orders` and `/api/seller/orders-fast` to include 'accepted' status:

```python
elif status == "in-transit":
    query = query.in_('status', ['accepted', 'in_transit', 'in-transit', 'picked-up'])
```

### 2. Frontend Display (seller_orders.js)
Updated to show 'accepted' orders as 'in-transit':

```javascript
else if (allStatuses.every(s => s === 'accepted')) {
    overall = 'in-transit';  // Show in In Transit tab
}
```

### 3. Added Debug Logging
Added logs to track:
- What status filter is being used
- What items are returned from database
- What status each item has

## How to Debug

### Step 1: Check Database
Run this query to see actual order statuses:

```sql
SELECT 
    co.id AS order_id,
    co.order_no,
    co.status AS order_status,
    coi.id AS item_id,
    coi.status AS item_status,
    coi.seller_id
FROM customer_orders co
JOIN customer_order_items coi ON co.id = coi.order_id
WHERE coi.seller_id = YOUR_SELLER_ID
ORDER BY co.id DESC
LIMIT 20;
```

Look for orders with status = 'accepted'

### Step 2: Check Backend Logs
When you click "In Transit" tab, look for these logs:

```
[seller orders API] Fetching orders for seller_id=XX, status filter='in-transit'
[seller orders API] Filtering for in-transit: ['accepted', 'in_transit', 'in-transit', 'picked-up']
[seller orders API] Found X items
[seller orders API]   Item 1: order_id=XX, status='accepted'
```

### Step 3: Check Browser Console
Open browser DevTools (F12) and look for:

```
[seller-orders] Fetching from API: /api/seller/orders?status=in-transit&t=...
[seller-orders] API returned X items
[seller-orders] Grouped into X unique orders
```

### Step 4: Check Network Tab
1. Open DevTools → Network tab
2. Click "In Transit" tab
3. Look for request to `/api/seller/orders?status=in-transit`
4. Check the response - does it include items with status='accepted'?

## Common Issues

### Issue 1: Status Value Mismatch
**Problem:** Database has 'accepted' but code checks for 'Accepted' (case sensitive)

**Solution:** We use `.lower()` in JavaScript and check multiple variations in Python

### Issue 2: Supabase Filter Syntax
**Problem:** Supabase `.in_()` method might not work as expected

**Test:** Try this in Python console:
```python
client.table('customer_order_items').select('*').in_('status', ['accepted']).execute()
```

### Issue 3: Frontend Not Calling Backend
**Problem:** JavaScript might be caching or not making the API call

**Solution:** Check Network tab, look for the API call with timestamp parameter

### Issue 4: Wrong API Endpoint
**Problem:** Frontend might be calling old endpoint

**Check:** Look in seller_orders.js for `loadOrders()` function

## Testing Steps

1. **Create test order:**
   - Place an order as buyer
   - Mark as ready as seller
   - Accept as rider (mobile app or API)

2. **Check database:**
   ```sql
   SELECT status FROM customer_order_items WHERE order_id = YOUR_ORDER_ID;
   SELECT status FROM customer_orders WHERE id = YOUR_ORDER_ID;
   ```
   Both should show 'accepted'

3. **Check web UI:**
   - Login as seller
   - Go to Orders page
   - Click "In Transit" tab
   - Should see the accepted order

4. **Check logs:**
   - Backend logs should show filtering for 'accepted'
   - Should return the order
   - Frontend should display it

## Quick Test API Call

Test the API directly in browser:
```
http://localhost:5000/api/seller/orders?status=in-transit
```

Should return JSON with orders that have status 'accepted', 'in_transit', or 'picked-up'

## If Still Not Working

### Check 1: Verify Backend Changes Applied
```bash
# Search for the updated filter
grep -n "in_transit.*in-transit.*picked-up" app.py
```

Should show the line with all 4 status values.

### Check 2: Restart Flask
```bash
# Stop Flask (Ctrl+C)
# Start again
python app.py
```

### Check 3: Clear Browser Cache
- Hard refresh: Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)
- Or clear cache in DevTools

### Check 4: Check Supabase Directly
Use Supabase dashboard to run query:
```sql
SELECT * FROM customer_order_items 
WHERE seller_id = YOUR_SELLER_ID 
AND status IN ('accepted', 'in_transit', 'picked-up');
```

## Expected Behavior

### When Rider Accepts Order:
1. ✅ Database: `customer_order_items.status` = 'accepted'
2. ✅ Database: `customer_orders.status` = 'accepted'
3. ✅ Backend API: Returns order when filtering for 'in-transit'
4. ✅ Frontend: Displays order in "In Transit" tab
5. ✅ UI: Shows badge as "In Transit"

### When Rider Picks Up:
1. ✅ Database: Both tables → 'in_transit'
2. ✅ Still in "In Transit" tab
3. ✅ Badge still shows "In Transit"

## Contact
If issue persists after all checks, provide:
1. Backend logs when clicking "In Transit" tab
2. Browser console logs
3. Network tab screenshot showing API response
4. Database query results showing order status
