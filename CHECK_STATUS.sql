-- Check the current status mismatch
-- This will show orders where main order is 'delivered' but items are not

SELECT 
    co.id as order_id,
    co.order_no,
    co.status as order_status,
    coi.id as item_id,
    coi.product_id,
    coi.status as item_status,
    coi.seller_id
FROM customer_orders co
JOIN customer_order_items coi ON co.id = coi.order_id
WHERE co.status = 'delivered'
ORDER BY co.id DESC
LIMIT 20;

-- Count how many items need to be fixed
SELECT 
    COUNT(*) as items_to_fix
FROM customer_order_items coi
JOIN customer_orders co ON coi.order_id = co.id
WHERE co.status = 'delivered'
AND coi.status != 'delivered';
