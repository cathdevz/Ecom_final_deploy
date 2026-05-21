-- ============================================
-- CREATE TABLES FOR BAN & REPORT SYSTEM
-- Run these queries in Supabase SQL Editor
-- ============================================

-- ============================================
-- 1. CREATE ban_account TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS ban_account (
  ban_id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL,
  banned_by INTEGER,
  reason TEXT NOT NULL,
  ban_type VARCHAR(20) NOT NULL DEFAULT 'permanent' CHECK (ban_type IN ('permanent', 'temporary')),
  expires_at TIMESTAMP,
  status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'lifted')),
  admin_notes TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  
  -- Foreign keys
  CONSTRAINT fk_ban_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_ban_admin FOREIGN KEY (banned_by) REFERENCES users(id) ON DELETE SET NULL
);

-- Create indexes for ban_account
CREATE INDEX IF NOT EXISTS idx_ban_user_id ON ban_account(user_id);
CREATE INDEX IF NOT EXISTS idx_ban_banned_by ON ban_account(banned_by);
CREATE INDEX IF NOT EXISTS idx_ban_status ON ban_account(status);
CREATE INDEX IF NOT EXISTS idx_ban_expires_at ON ban_account(expires_at);

-- Add comment to ban_account table
COMMENT ON TABLE ban_account IS 'Stores actual bans issued by admins';
COMMENT ON COLUMN ban_account.user_id IS 'The user who is banned';
COMMENT ON COLUMN ban_account.banned_by IS 'The admin user who banned this account';
COMMENT ON COLUMN ban_account.reason IS 'Reason for the ban';
COMMENT ON COLUMN ban_account.ban_type IS 'Type of ban: permanent or temporary';
COMMENT ON COLUMN ban_account.expires_at IS 'Expiration date for temporary bans';
COMMENT ON COLUMN ban_account.status IS 'Status of the ban: active or lifted';
COMMENT ON COLUMN ban_account.admin_notes IS 'Additional admin notes about the ban';

-- ============================================
-- 2. CREATE reported_accounts TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS reported_accounts (
  report_id SERIAL PRIMARY KEY,
  reported_user_id INTEGER NOT NULL,
  reported_by_user_id INTEGER NOT NULL,
  reason TEXT NOT NULL,
  description TEXT,
  status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'reviewed', 'dismissed')),
  admin_notes TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  
  -- Foreign keys
  CONSTRAINT fk_reported_user FOREIGN KEY (reported_user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_reporter_user FOREIGN KEY (reported_by_user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- Create indexes for reported_accounts
CREATE INDEX IF NOT EXISTS idx_reported_user_id ON reported_accounts(reported_user_id);
CREATE INDEX IF NOT EXISTS idx_reported_by_user_id ON reported_accounts(reported_by_user_id);
CREATE INDEX IF NOT EXISTS idx_report_status ON reported_accounts(status);
CREATE INDEX IF NOT EXISTS idx_report_created_at ON reported_accounts(created_at);

-- Add comment to reported_accounts table
COMMENT ON TABLE reported_accounts IS 'Stores user reports submitted by buyers, sellers, or riders';
COMMENT ON COLUMN reported_accounts.reported_user_id IS 'The user being reported';
COMMENT ON COLUMN reported_accounts.reported_by_user_id IS 'The user who made the report';
COMMENT ON COLUMN reported_accounts.reason IS 'Reason for the report';
COMMENT ON COLUMN reported_accounts.description IS 'Additional description/details';
COMMENT ON COLUMN reported_accounts.status IS 'Report status: pending, reviewed, or dismissed';
COMMENT ON COLUMN reported_accounts.admin_notes IS 'Admin notes about the report';

-- ============================================
-- 3. CREATE TRIGGER FOR updated_at
-- ============================================

-- Trigger function to update updated_at timestamp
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
-- DONE! Tables created successfully
-- ============================================

-- Verify tables were created
SELECT 'ban_account table created' as status 
WHERE EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'ban_account');

SELECT 'reported_accounts table created' as status 
WHERE EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'reported_accounts');
