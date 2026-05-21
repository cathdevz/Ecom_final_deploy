-- FORCE UPDATE - Update ALL items to 'delivered' where order is 'delivered'
-- This is a direct update without subquery

-- Step 1: Check before update
SELECT 
    'BEFORE UPDATE' as stage,
    COUNT(*) as total_items,
    COUNT(CASE WHEN status = 'delivered' THEN 1 END) as delivered_items,
    COUNT(CASE WHEN status != 'delivered' THEN 1 END) as not_delivered_items
FROM customer_order_items
WHERE order_id IN (SELECT id FROM customer_orders WHERE status = 'delivered');

-- Step 2: Do the update
UPDATE customer_order_items coi
SET status = 'delivered'
FROM customer_orders co
WHERE coi.order_id = co.id
AND co.status = 'delivered'
AND coi.status != 'delivered';

-- Step 3: Check after update
SELECT 
    'AFTER UPDATE' as stage,
    COUNT(*) as total_items,
    COUNT(CASE WHEN status = 'delivered' THEN 1 END) as delivered_items,
    COUNT(CASE WHEN status != 'delivered' THEN 1 END) as not_delivered_items
FROM customer_order_items
WHERE order_id IN (SELECT id FROM customer_orders WHERE status = 'delivered');

-- Step 4: Show the updated items
SELECT 
    co.id as order_id,
    co.order_no,
    co.status as order_status,
    coi.id as item_id,
    coi.status as item_status
FROM customer_orders co
JOIN customer_order_items coi ON co.id = coi.order_id
WHERE co.status = 'delivered'
ORDER BY co.id DESC
LIMIT 10;
