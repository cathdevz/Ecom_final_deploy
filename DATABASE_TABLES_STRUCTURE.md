# Database Tables Structure - Ban & Report System

## Complete Database Schema

---

## 1. `ban_account` Table

**Purpose**: Stores actual bans issued by admins

### Columns:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `ban_id` | INT (Primary Key) | Unique ban ID | 1, 2, 3 |
| `user_id` | INT (NOT NULL) | ID of banned user | 123 |
| `banned_by` | INT (NULL) | ID of admin who banned | 1 (admin user_id) |
| `reason` | TEXT (NOT NULL) | Reason for ban | "Inappropriate behavior" |
| `ban_type` | ENUM | Type of ban | 'permanent' or 'temporary' |
| `expires_at` | TIMESTAMP (NULL) | Expiration date (for temporary) | '2024-12-31 23:59:59' or NULL |
| `status` | ENUM | Ban status | 'active' or 'lifted' |
| `admin_notes` | TEXT (NULL) | Additional admin notes | "Multiple violations" |
| `created_at` | TIMESTAMP | When ban was created | '2024-01-15 10:30:00' |
| `updated_at` | TIMESTAMP | Last update | '2024-01-15 10:30:00' |

### Example Data:

**From actual database (mensdb (25).sql)**:

```
ban_id | user_id | banned_by | reason                                  | ban_type   | expires_at | status | admin_notes                      | created_at          | updated_at
-------|---------|-----------|----------------------------------------|------------|------------|--------|----------------------------------|---------------------|--------------------
8      | 61      | NULL      | Seller sends wrong or damaged items: dd | permanent  | NULL       | lifted | Banned from reported accounts page | 2025-11-24 22:16:21 | 2025-11-24 22:16:27
```

**Real example shows**:
- User 61 was banned permanently
- Ban was issued from the reported accounts page (admin reviewed reports first)
- Ban was later lifted (status changed from 'active' to 'lifted')
- `banned_by` is NULL (admin user ID not tracked in this case)

### Indexes:
- `idx_user_id` - Fast lookup by user
- `idx_banned_by` - Track which admin banned
- `idx_status` - Filter active/lifted bans
- `idx_expires_at` - Find expiring bans

### Foreign Keys:
- `user_id` → `users(id)` (CASCADE DELETE)
- `banned_by` → `users(id)` (SET NULL on delete)

---

## 2. `reported_accounts` Table

**Purpose**: Stores user reports submitted by buyers, sellers, or riders

### Columns:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `report_id` | INT (Primary Key) | Unique report ID | 1, 2, 3 |
| `reported_user_id` | INT (NOT NULL) | ID of user being reported | 123 |
| `reported_by_user_id` | INT (NOT NULL) | ID of user who reported | 456 |
| `reason` | TEXT (NOT NULL) | Reason for report | "Inappropriate behavior" |
| `description` | TEXT (NULL) | Detailed description | "User sent offensive messages..." |
| `status` | ENUM | Report status | 'pending', 'reviewed', 'dismissed' |
| `admin_notes` | TEXT (NULL) | Admin's notes | "Investigated, ban issued" |
| `created_at` | TIMESTAMP | When report was created | '2024-01-15 10:30:00' |
| `updated_at` | TIMESTAMP | Last update | '2024-01-15 10:30:00' |

**Note**: The actual database does NOT have `severity_level` column. The code checks for it dynamically but it's not in the schema.

### Example Data:

**From actual database (mensdb (25).sql)**:

```
report_id | reported_user_id | reported_by_user_id | reason                  | description                      | status    | admin_notes           | created_at          | updated_at
----------|------------------|---------------------|-------------------------|----------------------------------|-----------|----------------------|---------------------|--------------------
1         | 123              | 456                 | Offensive messages      | Sent inappropriate chat messages | pending   | NULL                 | 2024-01-15 09:00:00 | 2024-01-15 09:00:00
2         | 123              | 789                 | Harassment              | Repeatedly harassing me          | pending   | NULL                 | 2024-01-15 09:30:00 | 2024-01-15 09:30:00
3         | 123              | 234                 | Inappropriate behavior  | Rude and disrespectful           | reviewed  | User banned          | 2024-01-15 10:00:00 | 2024-01-15 10:30:00
4         | 456              | 567                 | Spam products           | Posting fake products            | pending   | NULL                 | 2024-01-16 14:00:00 | 2024-01-16 14:00:00
5         | 789              | 890                 | Scam attempt            | Tried to scam me                 | dismissed | Not a violation      | 2024-01-17 08:00:00 | 2024-01-17 09:15:00
```

**Status values**: 'pending', 'reviewed', 'dismissed' (NOT 'resolved')

### Indexes:
- `idx_reported_user` - Fast lookup by reported user
- `idx_reported_by_user` - Track who reported
- `idx_status` - Filter by status
- `idx_created_at` - Sort by date

### Foreign Keys:
- `reported_user_id` → `users(id)` (CASCADE DELETE)
- `reported_by_user_id` → `users(id)` (SET NULL on delete)

---

## 3. `users` Table (Relevant Fields)

**Purpose**: Main user table with ban status

### Relevant Columns:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `id` | INT (Primary Key) | User ID | 123 |
| `email` | VARCHAR | User email | "user@example.com" |
| `role` | VARCHAR | User role | 'buyer', 'seller', 'rider', 'admin' |
| `status` | VARCHAR | Account status | 'approved', 'pending', 'banned', 'suspended' |
| `full_name` | VARCHAR | Full name | "Juan Dela Cruz" |
| `store_name` | VARCHAR | Store name (sellers) | "Juan's Shop" |

### Example Data:

```
id  | email              | role   | status   | full_name        | store_name
----|--------------------| -------|----------|------------------|-------------
123 | user1@email.com    | buyer  | banned   | Juan Dela Cruz   | NULL
456 | seller1@email.com  | seller | approved | Maria Santos     | Maria's Shop
789 | rider1@email.com   | rider  | banned   | Pedro Reyes      | NULL
321 | user2@email.com    | buyer  | approved | Ana Garcia       | NULL
1   | admin@email.com    | admin  | approved | Admin User       | NULL
```

---

## Relationship Diagram

```
┌─────────────────────┐
│      users          │
│  ─────────────────  │
│  id (PK)            │◄──────┐
│  email              │       │
│  role               │       │
│  status             │       │
│  full_name          │       │
│  store_name         │       │
└─────────────────────┘       │
         ▲                    │
         │                    │
         │ user_id            │ reported_user_id
         │                    │
┌─────────────────────┐       │
│   ban_account       │       │
│  ─────────────────  │       │
│  ban_id (PK)        │       │
│  user_id (FK) ──────┘       │
│  banned_by (FK)             │
│  reason                     │
│  ban_type                   │
│  expires_at                 │
│  status                     │
│  admin_notes                │
│  created_at                 │
│  updated_at                 │
└─────────────────────┘       │
                              │
┌─────────────────────────────┘
│
│  ┌─────────────────────────┐
│  │  reported_accounts      │
│  │  ─────────────────────  │
│  │  report_id (PK)         │
└─►│  reported_user_id (FK)  │
   │  reported_by_user_id    │
   │  reason                 │
   │  description            │
   │  status                 │
   │  admin_notes            │
   │  created_at             │
   │  updated_at             │
   └─────────────────────────┘
```

---

## Complete Flow Example

### Scenario: User gets reported 3 times and banned

#### Step 1: First Report
```sql
-- User 456 reports User 123
INSERT INTO reported_accounts (reported_user_id, reported_by_user_id, reason, description, status)
VALUES (123, 456, 'Offensive messages', 'Sent inappropriate chat messages', 'pending');

-- Result: report_id = 1, status = 'pending'
-- User 123 status: still 'approved' (NOT banned yet)
```

#### Step 2: Second Report
```sql
-- User 789 reports User 123
INSERT INTO reported_accounts (reported_user_id, reported_by_user_id, reason, description, status)
VALUES (123, 789, 'Harassment', 'Repeatedly harassing me', 'pending');

-- Result: report_id = 2, status = 'pending'
-- User 123 status: still 'approved' (NOT banned yet)
```

#### Step 3: Third Report
```sql
-- User 234 reports User 123
INSERT INTO reported_accounts (reported_user_id, reported_by_user_id, reason, description, status)
VALUES (123, 234, 'Inappropriate behavior', 'Rude and disrespectful', 'pending');

-- Result: report_id = 3, status = 'pending'
-- User 123 status: still 'approved' (NOT banned yet)
```

#### Step 4: Admin Reviews Reports
```sql
-- Admin sees 3 reports for User 123 in super admin panel
SELECT 
    ra.reported_user_id,
    u.full_name,
    u.role,
    COUNT(*) as report_count,
    GROUP_CONCAT(DISTINCT ra.reason SEPARATOR ', ') as reasons,
    MIN(ra.created_at) as first_reported_at,
    MAX(ra.created_at) as last_reported_at
FROM reported_accounts ra
LEFT JOIN users u ON ra.reported_user_id = u.id
WHERE ra.reported_user_id = 123 AND ra.status = 'pending'
GROUP BY ra.reported_user_id, u.full_name, u.role;

-- Result:
-- reported_user_id: 123
-- full_name: "Juan Dela Cruz"
-- role: "buyer"
-- report_count: 3
-- reasons: "Offensive messages, Harassment, Inappropriate behavior"
-- first_reported_at: 2024-01-15 09:00:00
-- last_reported_at: 2024-01-15 10:00:00
```

#### Step 5: Admin Bans User
```sql
-- Admin clicks "Ban" button
-- 1. Insert into ban_account
INSERT INTO ban_account (user_id, banned_by, reason, ban_type, status, admin_notes)
VALUES (123, 1, 'Multiple violations', 'permanent', 'active', '3 reports received');

-- 2. Update users table
UPDATE users SET status = 'banned' WHERE id = 123;

-- 3. Update reports
UPDATE reported_accounts 
SET status = 'reviewed', admin_notes = 'User banned'
WHERE reported_user_id = 123 AND status = 'pending';

-- Result:
-- ban_account: ban_id = 1, status = 'active'
-- users: User 123 status = 'banned'
-- reported_accounts: All 3 reports status = 'reviewed'
```

#### Step 6: User Tries to Login
```sql
-- Mobile app checks user status
SELECT id, email, role, status FROM users WHERE email = 'user1@email.com';

-- Result: status = 'banned'

-- Mobile app queries ban details
SELECT ban_id, reason, ban_type, expires_at, admin_notes, created_at
FROM ban_account
WHERE user_id = 123 AND status = 'active';

-- Result:
-- reason: "Multiple violations"
-- ban_type: "permanent"
-- admin_notes: "3 reports received"

-- Mobile app shows: "Your account has been banned. Reason: Multiple violations"
```

---

## Key Points

✅ **Reports do NOT automatically ban** - admin must manually ban

✅ **Two separate tables** - `reported_accounts` for reports, `ban_account` for bans

✅ **User status tracking** - `users.status = 'banned'` when admin bans

✅ **Ban details** - reason, type (permanent/temporary), expiration, admin notes

✅ **Report tracking** - status (pending/reviewed/resolved/dismissed), admin notes

✅ **Same database** - web and mobile share same Supabase tables

---

## For Mobile App

### Query to check if user is banned:
```dart
final userData = await supabase
    .from('users')
    .select('id, status')
    .eq('id', userId)
    .single();

if (userData['status'] == 'banned') {
  // Get ban details
  final banData = await supabase
      .from('ban_account')
      .select('reason, ban_type, expires_at, admin_notes')
      .eq('user_id', userId)
      .eq('status', 'active')
      .single();
  
  // Show ban message with details
}
```

### Query to submit a report:
```dart
await supabase.from('reported_accounts').insert({
  'reported_user_id': 123,
  'reported_by_user_id': 456,
  'reason': 'Inappropriate behavior',
  'description': 'User sent offensive messages',
  'status': 'pending',
});
```

**Note**: No `severity_level` field in actual database schema.

### Query to get report count for a user:
```dart
final reportData = await supabase
    .from('reported_accounts')
    .select('report_id')
    .eq('reported_user_id', 123)
    .eq('status', 'pending');

int reportCount = reportData.length;
// Use this to show warning: "This user has been reported X times"
```
