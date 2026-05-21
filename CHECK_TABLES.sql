-- ============================================
-- CHECK EXISTING TABLE STRUCTURE
-- Run this in Supabase SQL Editor
-- ============================================

-- Check ban_account table structure
SELECT 
    column_name,
    data_type,
    character_maximum_length,
    is_nullable,
    column_default
FROM information_schema.columns
WHERE table_name = 'ban_account'
ORDER BY ordinal_position;

-- Check reported_accounts table structure
SELECT 
    column_name,
    data_type,
    character_maximum_length,
    is_nullable,
    column_default
FROM information_schema.columns
WHERE table_name = 'reported_accounts'
ORDER BY ordinal_position;
