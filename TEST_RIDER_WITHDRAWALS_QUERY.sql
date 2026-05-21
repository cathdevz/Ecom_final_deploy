-- Test query for rider withdrawals (PostgreSQL syntax)
-- This is what the superadmin should be running

SELECT 
    'rider_' || w.withdrawal_id::text as withdrawal_id, 
    w.rider_id as user_id, 
    COALESCE(w.amount, w.withdrawal_amount, 0) as amount, 
    w.bank_account, 
    w.bank_name,
    w.account_holder_name,
    'pending' as status, 
    w.requested_at,
    u.full_name,
    u.email,
    u.role,
    NULL as store_name
FROM rider_withdrawals w
LEFT JOIN users u ON w.rider_id = u.id
WHERE COALESCE(w.status, 'pending') = 'pending'
ORDER BY w.requested_at ASC;

-- If this returns results, the superadmin should show them
-- If this returns empty, check:
-- 1. Are there any rider withdrawals? SELECT * FROM rider_withdrawals;
-- 2. Are they all pending? SELECT status, COUNT(*) FROM rider_withdrawals GROUP BY status;
-- 3. Do the riders exist? SELECT * FROM users WHERE role = 'rider';
