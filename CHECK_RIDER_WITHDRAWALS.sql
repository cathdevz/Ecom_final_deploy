-- Check if rider withdrawals exist in database

-- 1. Check all rider withdrawals
SELECT 
    w.withdrawal_id,
    w.rider_id,
    w.withdrawal_amount,
    w.amount,
    w.status,
    w.requested_at,
    u.full_name,
    u.email,
    u.role
FROM rider_withdrawals w
LEFT JOIN users u ON w.rider_id = u.id
ORDER BY w.created_at DESC
LIMIT 10;

-- 2. Check pending withdrawals specifically
SELECT 
    w.withdrawal_id,
    w.rider_id,
    COALESCE(w.amount, w.withdrawal_amount, 0) as amount,
    w.status,
    w.requested_at,
    u.full_name,
    u.email
FROM rider_withdrawals w
LEFT JOIN users u ON w.rider_id = u.id
WHERE COALESCE(w.status, 'pending') = 'pending'
ORDER BY w.requested_at DESC;

-- 3. Check if rider exists
SELECT id, full_name, email, role
FROM users
WHERE role = 'rider'
LIMIT 5;

-- 4. Count pending withdrawals
SELECT COUNT(*) as pending_count
FROM rider_withdrawals
WHERE COALESCE(status, 'pending') = 'pending';
