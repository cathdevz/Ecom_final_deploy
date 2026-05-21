# Ban vs Report Logic - Complete Guide

## IMPORTANT: Reports DO NOT Automatically Ban Users

Your system is correctly designed - **reporting a user does NOT automatically ban them**. Admin approval is required.

---

## Two Separate Database Tables

### 1. `reported_accounts` Table
- Stores user reports submitted by buyers, sellers, or riders
- Status: `pending`, `reviewed`, `resolved`, `dismissed`
- Purpose: Track complaints and violations for admin review

### 2. `ban_account` Table  
- Stores actual bans issued by admins
- Status: `active`, `lifted`
- Purpose: Track banned users and ban details (reason, type, expiration)

---

## Correct Flow: Report → Review → Ban

### Step 1: User Reports Another User
**Endpoint**: `POST /api/report-user`

**What happens**:
- Creates entry in `reported_accounts` table with status = `'pending'`
- Does NOT ban the user
- Does NOT change `users.status`
- Sends email notification to admin (if configured)

**Code location**: `app.py` line 8281-8500

**Example**:
```javascript
// User reports another user
POST /api/report-user
{
  "reported_user_id": 123,
  "reason": "Inappropriate behavior",
  "severity_level": "high",
  "description": "User sent offensive messages"
}

// Result: Report created, user NOT banned
```

**Anti-spam protection**:
- Users cannot report the same person twice within 24 hours
- Users cannot report themselves

---

### Step 2: Admin Reviews Report
**Location**: Super Admin Panel → Reported Accounts

**What admin sees**:
- List of all reports grouped by reported user
- Report count per user
- Reasons for reports
- Reporter names
- Report dates
- Current status

**Admin options**:
1. Dismiss report (if invalid)
2. Mark as reviewed (for tracking)
3. Ban the user (if violation confirmed)

---

### Step 3: Admin Bans User (If Violation Confirmed)
**Endpoint**: `POST /api/reported-accounts/ban`

**What happens**:
1. Creates entry in `ban_account` table with status = `'active'`
2. Updates `users.status = 'banned'`
3. User can no longer log in or use the platform

**Code location**: `super_admin.py` line 1218-1280

**Ban types**:
- **Permanent**: No expiration date
- **Temporary**: Has `expires_at` date

**Example**:
```javascript
// Admin bans user after reviewing report
POST /api/reported-accounts/ban
{
  "user_id": 123,
  "reason": "Violation of terms of service",
  "ban_type": "permanent",
  "admin_notes": "Multiple reports of offensive behavior"
}

// Result: User is now banned
```

---

### Step 4: Admin Can Unban User (Optional)
**Endpoint**: `POST /api/banned-accounts/unban`

**What happens**:
1. Updates `ban_account.status = 'lifted'`
2. Updates `users.status = 'approved'` (or original status)
3. User can log in again

---

## Database Schema

### `reported_accounts` Table
```sql
- report_id (primary key)
- reported_user_id (user being reported)
- reported_by_user_id (user who reported)
- reason (text)
- severity_level (low/medium/high/critical)
- description (optional details)
- status (pending/reviewed/resolved/dismissed)
- admin_notes (optional)
- created_at
- updated_at
```

### `ban_account` Table
```sql
- ban_id (primary key)
- user_id (banned user)
- banned_by (admin who banned)
- reason (text)
- ban_type (permanent/temporary)
- expires_at (for temporary bans)
- status (active/lifted)
- admin_notes (optional)
- created_at
- updated_at
```

### `users` Table (relevant fields)
```sql
- id
- status (approved/pending/banned/suspended)
- role (buyer/seller/rider/admin)
```

---

## Key Points

✅ **Reports are NOT bans** - they are complaints that need admin review

✅ **No automatic banning** - there is no threshold (e.g., "3 reports = auto-ban")

✅ **Admin approval required** - only admins can ban users through the super admin panel

✅ **Two-table system** - `reported_accounts` for reports, `ban_account` for actual bans

✅ **User status tracking** - `users.status = 'banned'` when admin bans, not when reported

---

## For Mobile App Implementation

### Report User Feature
```dart
// Mobile app should call this endpoint
POST /api/report-user
{
  "reported_user_id": 123,
  "reason": "Inappropriate behavior",
  "severity_level": "high",
  "description": "Details here"
}

// Show success message to user
"Thank you for your report. Our team will review it shortly."
```

### Check If User Is Banned
```dart
// When user logs in, check their status
if (user.status == 'banned') {
  // Show banned message
  // Prevent login
}
```

---

## Summary

| Action | Who | Table | Effect |
|--------|-----|-------|--------|
| Report user | Any user | `reported_accounts` | Creates report, NO ban |
| Review report | Admin | `reported_accounts` | Updates status, NO ban |
| Ban user | Admin | `ban_account` + `users` | User is banned |
| Unban user | Admin | `ban_account` + `users` | User is unbanned |

**Bottom line**: Reporting ≠ Banning. Admin must manually ban after reviewing reports.
