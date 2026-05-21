-- Fix Item Status Mismatch
-- This script updates customer_order_items.status to match customer_orders.status
-- when the main order is 'delivered' but items are still 'in_transit'

-- Step 1: Check the current mismatch
SELECT 
    co.id as order_id,
    co.order_no,
    co.status as order_status,
    COUNT(coi.id) as total_items,
    COUNT(CASE WHEN coi.status = 'in_transit' THEN 1 END) as in_transit_items,
    COUNT(CASE WHEN coi.status = 'delivered' THEN 1 END) as delivered_items
FROM customer_orders co
LEFT JOIN customer_order_items coi ON co.id = coi.order_id
WHERE co.status = 'delivered'
GROUP BY co.id, co.order_no, co.status
HAVING COUNT(CASE WHEN coi.status = 'in_transit' THEN 1 END) > 0;

-- Step 2: Fix the mismatch - Update items to 'delivered' when order is 'delivered'
UPDATE customer_order_items
SET status = 'delivered'
WHERE order_id IN (
    SELECT id 
    FROM customer_orders 
    WHERE status = 'delivered'
)
AND status != 'delivered';

-- Step 3: Verify the fix
SELECT 
    co.id as order_id,
    co.order_no,
    co.status as order_status,
    COUNT(coi.id) as total_items,
    COUNT(CASE WHEN coi.status = 'in_transit' THEN 1 END) as in_transit_items,
    COUNT(CASE WHEN coi.status = 'delivered' THEN 1 END) as delivered_items
FROM customer_orders co
LEFT JOIN customer_order_items coi ON co.id = coi.order_id
WHERE co.status = 'delivered'
GROUP BY co.id, co.order_no, co.status;

-- Expected result: All items should have status = 'delivered' when order status = 'delivered'
