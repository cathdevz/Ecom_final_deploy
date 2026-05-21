-- ============================================
-- FIX ban_account TABLE
-- Run this in Supabase SQL Editor
-- ============================================

-- 1. Add default values for ban_type and status
ALTER TABLE ban_account 
  ALTER COLUMN ban_type SET DEFAULT 'permanent';

ALTER TABLE ban_account 
  ALTER COLUMN status SET DEFAULT 'active';

-- 2. Make created_at and updated_at NOT NULL
ALTER TABLE ban_account 
  ALTER COLUMN created_at SET NOT NULL,
  ALTER COLUMN created_at SET DEFAULT NOW();

ALTER TABLE ban_account 
  ALTER COLUMN updated_at SET NOT NULL,
  ALTER COLUMN updated_at SET DEFAULT NOW();

-- 3. Add CHECK constraints for ban_type and status
ALTER TABLE ban_account 
  DROP CONSTRAINT IF EXISTS ban_account_ban_type_check;

ALTER TABLE ban_account 
  ADD CONSTRAINT ban_account_ban_type_check 
  CHECK (ban_type IN ('permanent', 'temporary'));

ALTER TABLE ban_account 
  DROP CONSTRAINT IF EXISTS ban_account_status_check;

ALTER TABLE ban_account 
  ADD CONSTRAINT ban_account_status_check 
  CHECK (status IN ('active', 'lifted'));

-- 4. Add CHECK constraint for status in reported_accounts
ALTER TABLE reported_accounts 
  DROP CONSTRAINT IF EXISTS reported_accounts_status_check;

ALTER TABLE reported_accounts 
  ADD CONSTRAINT reported_accounts_status_check 
  CHECK (status IN ('pending', 'reviewed', 'dismissed'));

-- 5. Create trigger for auto-updating updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to ban_account
DROP TRIGGER IF EXISTS update_ban_account_updated_at ON ban_account;
CREATE TRIGGER update_ban_account_updated_at
  BEFORE UPDATE ON ban_account
  FOR EACH ROW
  EXECUTE FUNCTION update_updated_at_column();

-- Apply trigger to reported_accounts
DROP TRIGGER IF EXISTS update_reported_accounts_updated_at ON reported_accounts;
CREATE TRIGGER update_reported_accounts_updated_at
  BEFORE UPDATE ON reported_accounts
  FOR EACH ROW
  EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- VERIFY FIXES
-- ============================================

-- Check ban_account structure again
SELECT 
    column_name,
    data_type,
    is_nullable,
    column_default
FROM information_schema.columns
WHERE table_name = 'ban_account'
ORDER BY ordinal_position;

-- Check constraints
SELECT
    constraint_name,
    constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'ban_account';
