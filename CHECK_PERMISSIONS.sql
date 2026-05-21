-- Check if Row Level Security (RLS) is enabled
SELECT tablename, rowsecurity 
FROM pg_tables 
WHERE tablename IN ('customer_orders', 'customer_order_items');

-- Check RLS policies on customer_order_items
SELECT 
    schemaname,
    tablename,
    policyname,
    permissive,
    roles,
    cmd,
    qual,
    with_check
FROM pg_policies 
WHERE tablename = 'customer_order_items';

-- Try to see if we can select the items
SELECT COUNT(*) as total_items
FROM customer_order_items;

-- Try to see if we can select items that need updating
SELECT COUNT(*) as items_to_update
FROM customer_order_items coi
WHERE order_id IN (
    SELECT id FROM customer_orders WHERE status = 'delivered'
)
AND status != 'delivered';
