# Supabase Queries - Ban & Report System

## Complete Flow with Supabase Queries

---

## Step 1: User Reports Another User

### Scenario: 3 users report User B (user_id = 123)

**User A (user_id = 456) reports User B**:
```sql
-- Supabase SQL Editor
INSERT INTO reported_accounts (reported_user_id, reported_by_user_id, reason, description, status)
VALUES (123, 456, 'Offensive messages', 'Sent inappropriate chat messages', 'pending');
```

**Flutter/Dart (Mobile App)**:
```dart
await supabase.from('reported_accounts').insert({
  'reported_user_id': 123,
  'reported_by_user_id': 456,
  'reason': 'Offensive messages',
  'description': 'Sent inappropriate chat messages',
  'status': 'pending',
});
```

**User C (user_id = 789) reports User B**:
```sql
INSERT INTO reported_accounts (reported_user_id, reported_by_user_id, reason, description, status)
VALUES (123, 789, 'Harassment', 'Repeatedly harassing me', 'pending');
```

**User D (user_id = 234) reports User B**:
```sql
INSERT INTO reported_accounts (reported_user_id, reported_by_user_id, reason, description, status)
VALUES (123, 234, 'Inappropriate behavior', 'Rude and disrespectful', 'pending');
```

**Result**: 3 reports created in `reported_accounts` table, User B is NOT banned yet.

---

## Step 2: Admin Views All Reports for User B

### Query to see all pending reports for a specific user:

**SQL**:
```sql
SELECT 
    ra.report_id,
    ra.reported_user_id,
    ra.reported_by_user_id,
    ra.reason,
    ra.description,
    ra.status,
    ra.created_at,
    u_reported.full_name as reported_user_name,
    u_reported.email as reported_user_email,
    u_reported.role as reported_user_role,
    u_reporter.full_name as reporter_name
FROM reported_accounts ra
LEFT JOIN users u_reported ON ra.reported_user_id = u_reported.id
LEFT JOIN users u_reporter ON ra.reported_by_user_id = u_reporter.id
WHERE ra.reported_user_id = 123
  AND ra.status = 'pending'
ORDER BY ra.created_at DESC;
```

**Flutter/Dart**:
```dart
final reports = await supabase
    .from('reported_accounts')
    .select('''
      report_id,
      reported_user_id,
      reported_by_user_id,
      reason,
      description,
      status,
      created_at,
      reported_user:users!reported_user_id(full_name, email, role),
      reporter:users!reported_by_user_id(full_name)
    ''')
    .eq('reported_user_id', 123)
    .eq('status', 'pending')
    .order('created_at', ascending: false);
```

**Result**:
```
report_id | reported_user_name | reporter_name  | reason                 | created_at
----------|-------------------|----------------|------------------------|--------------------
3         | Juan Dela Cruz    | Ana Garcia     | Inappropriate behavior | 2024-01-15 10:00:00
2         | Juan Dela Cruz    | Pedro Reyes    | Harassment             | 2024-01-15 09:30:00
1         | Juan Dela Cruz    | Maria Santos   | Offensive messages     | 2024-01-15 09:00:00
```

---

## Step 3: Admin Views Report Count Summary

### Query to see how many reports each user has:

**SQL**:
```sql
SELECT 
    ra.reported_user_id,
    u.full_name,
    u.email,
    u.role,
    u.status as user_status,
    COUNT(*) as report_count,
    GROUP_CONCAT(ra.reason SEPARATOR ', ') as all_reasons,
    MIN(ra.created_at) as first_report_date,
    MAX(ra.created_at) as last_report_date
FROM reported_accounts ra
LEFT JOIN users u ON ra.reported_user_id = u.id
WHERE ra.status = 'pending'
GROUP BY ra.reported_user_id, u.full_name, u.email, u.role, u.status
HAVING COUNT(*) >= 1
ORDER BY report_count DESC, last_report_date DESC;
```

**Flutter/Dart** (using RPC function):
```dart
// First, create this function in Supabase SQL Editor:
/*
CREATE OR REPLACE FUNCTION get_report_summary()
RETURNS TABLE (
  reported_user_id INT,
  full_name TEXT,
  email TEXT,
  role TEXT,
  user_status TEXT,
  report_count BIGINT,
  first_report_date TIMESTAMP,
  last_report_date TIMESTAMP
) AS $$
BEGIN
  RETURN QUERY
  SELECT 
    ra.reported_user_id,
    u.full_name,
    u.email,
    u.role,
    u.status as user_status,
    COUNT(*) as report_count,
    MIN(ra.created_at) as first_report_date,
    MAX(ra.created_at) as last_report_date
  FROM reported_accounts ra
  LEFT JOIN users u ON ra.reported_user_id = u.id
  WHERE ra.status = 'pending'
  GROUP BY ra.reported_user_id, u.full_name, u.email, u.role, u.status
  HAVING COUNT(*) >= 1
  ORDER BY report_count DESC, last_report_date DESC;
END;
$$ LANGUAGE plpgsql;
*/

// Then call it from Flutter:
final summary = await supabase.rpc('get_report_summary');
```

**Result**:
```
reported_user_id | full_name      | email              | role   | report_count | first_report_date   | last_report_date
-----------------|----------------|--------------------| -------|--------------|---------------------|--------------------
123              | Juan Dela Cruz | juan@email.com     | buyer  | 3            | 2024-01-15 09:00:00 | 2024-01-15 10:00:00
456              | Maria Santos   | maria@email.com    | seller | 1            | 2024-01-16 14:00:00 | 2024-01-16 14:00:00
```

---

## Step 4: Admin Decides to Ban User B

### Transaction: Ban user and update reports

**SQL** (Run as transaction):
```sql
BEGIN;

-- 1. Insert into ban_account table
INSERT INTO ban_account (user_id, banned_by, reason, ban_type, status, admin_notes)
VALUES (
  123,                                    -- user_id (User B)
  1,                                      -- banned_by (admin user_id)
  'Multiple violations',                  -- reason
  'permanent',                            -- ban_type ('permanent' or 'temporary')
  'active',                               -- status
  '3 reports received for offensive behavior' -- admin_notes
);

-- 2. Update user status to 'banned'
UPDATE users 
SET status = 'banned' 
WHERE id = 123;

-- 3. Update all pending reports to 'reviewed'
UPDATE reported_accounts 
SET 
  status = 'reviewed',
  admin_notes = 'User banned after review',
  updated_at = NOW()
WHERE reported_user_id = 123 
  AND status = 'pending';

COMMIT;
```

**Flutter/Dart** (using RPC function for transaction):
```dart
// First, create this function in Supabase SQL Editor:
/*
CREATE OR REPLACE FUNCTION ban_user_with_reports(
  p_user_id INT,
  p_banned_by INT,
  p_reason TEXT,
  p_ban_type TEXT,
  p_admin_notes TEXT
)
RETURNS JSON AS $$
DECLARE
  v_ban_id INT;
  v_affected_reports INT;
BEGIN
  -- Insert into ban_account
  INSERT INTO ban_account (user_id, banned_by, reason, ban_type, status, admin_notes)
  VALUES (p_user_id, p_banned_by, p_reason, p_ban_type, 'active', p_admin_notes)
  RETURNING ban_id INTO v_ban_id;
  
  -- Update user status
  UPDATE users SET status = 'banned' WHERE id = p_user_id;
  
  -- Update reports
  UPDATE reported_accounts 
  SET status = 'reviewed', admin_notes = 'User banned after review', updated_at = NOW()
  WHERE reported_user_id = p_user_id AND status = 'pending';
  
  GET DIAGNOSTICS v_affected_reports = ROW_COUNT;
  
  RETURN json_build_object(
    'success', true,
    'ban_id', v_ban_id,
    'reports_updated', v_affected_reports
  );
END;
$$ LANGUAGE plpgsql;
*/

// Then call it from Flutter:
final result = await supabase.rpc('ban_user_with_reports', params: {
  'p_user_id': 123,
  'p_banned_by': 1,
  'p_reason': 'Multiple violations',
  'p_ban_type': 'permanent',
  'p_admin_notes': '3 reports received for offensive behavior',
});

print('Ban ID: ${result['ban_id']}');
print('Reports updated: ${result['reports_updated']}');
```

**Result**:
- New entry in `ban_account` table (ban_id = 1, status = 'active')
- `users` table: User 123 status = 'banned'
- `reported_accounts` table: All 3 reports status = 'reviewed'

---

## Step 5: User B Tries to Login

### Check if user is banned:

**SQL**:
```sql
-- Check user status
SELECT id, email, role, status 
FROM users 
WHERE id = 123;

-- If status = 'banned', get ban details
SELECT 
  ban_id,
  reason,
  ban_type,
  expires_at,
  admin_notes,
  created_at
FROM ban_account
WHERE user_id = 123 
  AND status = 'active'
LIMIT 1;
```

**Flutter/Dart**:
```dart
// Check user status
final userData = await supabase
    .from('users')
    .select('id, email, role, status')
    .eq('id', 123)
    .single();

if (userData['status'] == 'banned') {
  // Get ban details
  final banData = await supabase
      .from('ban_account')
      .select('ban_id, reason, ban_type, expires_at, admin_notes, created_at')
      .eq('user_id', 123)
      .eq('status', 'active')
      .maybeSingle();
  
  if (banData != null) {
    // Show ban message
    String message = 'Your account has been banned.\n';
    message += 'Reason: ${banData['reason']}\n';
    
    if (banData['ban_type'] == 'temporary' && banData['expires_at'] != null) {
      message += 'Expires: ${banData['expires_at']}';
    } else {
      message += 'This is a permanent ban.';
    }
    
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('Account Banned'),
        content: Text(message),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text('OK'),
          ),
        ],
      ),
    );
  }
}
```

**Result**:
```
User status: banned
Ban reason: Multiple violations
Ban type: permanent
Admin notes: 3 reports received for offensive behavior
```

---

## Step 6: Admin Lifts Ban (Optional)

### Unban user:

**SQL**:
```sql
BEGIN;

-- 1. Update ban_account status to 'lifted'
UPDATE ban_account 
SET 
  status = 'lifted',
  admin_notes = CONCAT(admin_notes, ' | Ban lifted on ', NOW()),
  updated_at = NOW()
WHERE user_id = 123 
  AND status = 'active';

-- 2. Update user status back to 'approved'
UPDATE users 
SET status = 'approved' 
WHERE id = 123;

COMMIT;
```

**Flutter/Dart** (using RPC function):
```dart
// First, create this function in Supabase SQL Editor:
/*
CREATE OR REPLACE FUNCTION unban_user(p_user_id INT)
RETURNS JSON AS $$
BEGIN
  -- Update ban_account
  UPDATE ban_account 
  SET status = 'lifted', updated_at = NOW()
  WHERE user_id = p_user_id AND status = 'active';
  
  -- Update user status
  UPDATE users SET status = 'approved' WHERE id = p_user_id;
  
  RETURN json_build_object('success', true, 'message', 'User unbanned successfully');
END;
$$ LANGUAGE plpgsql;
*/

// Then call it from Flutter:
final result = await supabase.rpc('unban_user', params: {
  'p_user_id': 123,
});

print(result['message']); // "User unbanned successfully"
```

**Result**:
- `ban_account` table: status changed to 'lifted'
- `users` table: User 123 status = 'approved'
- User can now login again

---

## Additional Useful Queries

### Check if user has active ban:
```dart
final activeBan = await supabase
    .from('ban_account')
    .select('ban_id')
    .eq('user_id', 123)
    .eq('status', 'active')
    .maybeSingle();

bool isBanned = activeBan != null;
```

### Get all reports by a specific user:
```dart
final myReports = await supabase
    .from('reported_accounts')
    .select('report_id, reported_user_id, reason, status, created_at')
    .eq('reported_by_user_id', 456)
    .order('created_at', ascending: false);
```

### Check if user already reported someone today:
```dart
final existingReport = await supabase
    .from('reported_accounts')
    .select('report_id')
    .eq('reported_user_id', 123)
    .eq('reported_by_user_id', 456)
    .gte('created_at', DateTime.now().subtract(Duration(days: 1)).toIso8601String())
    .maybeSingle();

if (existingReport != null) {
  print('You already reported this user recently');
}
```

### Get ban history for a user:
```dart
final banHistory = await supabase
    .from('ban_account')
    .select('ban_id, reason, ban_type, status, created_at, updated_at')
    .eq('user_id', 123)
    .order('created_at', ascending: false);
```

---

## Summary

| Action | Table(s) | Query Type |
|--------|----------|------------|
| Submit report | `reported_accounts` | INSERT |
| View reports | `reported_accounts` + `users` | SELECT with JOIN |
| Ban user | `ban_account` + `users` + `reported_accounts` | INSERT + UPDATE (transaction) |
| Check if banned | `users` + `ban_account` | SELECT |
| Unban user | `ban_account` + `users` | UPDATE (transaction) |
| Get report count | `reported_accounts` | SELECT with COUNT |

**Key Points**:
- Always use transactions when updating multiple tables
- Check `users.status` first, then query `ban_account` for details
- Update `reported_accounts.status` to 'reviewed' after banning
- Use RPC functions for complex operations in mobile app
