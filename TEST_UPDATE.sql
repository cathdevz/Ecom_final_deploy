-- Simple test to see if we can update at all

-- Step 1: Find one specific item to test
SELECT 
    coi.id as item_id,
    coi.order_id,
    coi.status as current_status,
    co.status as order_status
FROM customer_order_items coi
JOIN customer_orders co ON coi.order_id = co.id
WHERE co.status = 'delivered'
AND coi.status != 'delivered'
LIMIT 1;

-- Step 2: Try to update just ONE item (replace 123 with actual item_id from Step 1)
-- UPDATE customer_order_items
-- SET status = 'delivered'
-- WHERE id = 123;  -- Replace with actual item_id

-- Step 3: Check if it worked
-- SELECT id, order_id, status FROM customer_order_items WHERE id = 123;
