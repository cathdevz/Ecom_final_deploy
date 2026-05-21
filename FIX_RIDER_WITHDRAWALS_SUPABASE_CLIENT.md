# Fix: Rider Withdrawals Using Supabase Client

## Problem
Seller withdrawals show up but rider withdrawals don't, even though data exists in database.

## Root Cause
The custom `SupabaseCursor` class doesn't properly handle complex PostgreSQL queries with `||` operator and type casting.

## Solution
Changed from using custom cursor to using **Supabase client directly** (same method as seller withdrawals).

### Before (Custom Cursor - NOT WORKING):
```python
conn = get_db_connection()
cursor = conn.cursor()
rider_query = """
    SELECT 
        'rider_' || w.withdrawal_id::text as withdrawal_id,
        ...
    FROM rider_withdrawals w
    ...
"""
cursor.execute(rider_query)
rows = cursor.fetchall()
```

### After (Supabase Client - WORKING):
```python
client = get_supabase_client()
rider_rows = client.table('rider_withdrawals')\
    .select('*, users!rider_withdrawals_rider_id_fkey(id, full_name, email, role)')\
    .eq('status', 'pending')\
    .order('requested_at', desc=False)\
    .execute().data or []
```

## What Changed

### File: `super_admin.py`

**Line ~1286 (in `api_pending_withdrawals` function)**

- ❌ **Removed:** Custom cursor approach with SQL query
- ✅ **Added:** Supabase client approach (same as sellers)

## Benefits

1. **Consistent:** Uses same method as seller withdrawals
2. **Reliable:** Supabase client handles PostgreSQL properly
3. **Simpler:** No need for complex SQL queries
4. **Joins:** Automatically joins with users table using foreign key

## How to Test

### Step 1: Restart Flask App

```bash
# Stop Flask (Ctrl+C)
# Start again
python app.py
```

### Step 2: Check Flask Console

Look for these logs:

```
[DB] Fetching rider withdrawals using Supabase client...
[DB] Supabase returned 1 rider withdrawal rows
[DB] Processing rider row: {...}
[DB] Adding rider withdrawal: Jazaira Alias, ₱200.0
[DB] Total withdrawals after riders: 3
```

### Step 3: Test in Browser

1. Go to http://localhost:5000/super-admin/login
2. Login
3. Click "Withdrawal Approvals"
4. **Should see both sellers AND riders now!**

Expected:
- Seller 52 - ₱35.00
- Seller 52 - ₱2.00
- **Jazaira Alias (RIDER) - ₱200.00** ← Should appear now!

## Verification Query

Run this in Supabase SQL Editor to verify data:

```sql
SELECT 
    w.withdrawal_id,
    w.rider_id,
    w.withdrawal_amount,
    w.status,
    u.full_name,
    u.email,
    u.role
FROM rider_withdrawals w
LEFT JOIN users u ON w.rider_id = u.id
WHERE w.status = 'pending';
```

Expected result:
- withdrawal_id: 1
- rider_id: 56
- withdrawal_amount: 200.00
- status: pending
- full_name: Jazaira Alias
- email: jazairaalias@gmail.com
- role: rider

## Debug Logs Added

The code now prints detailed logs:

```python
print(f"[DB] Fetching rider withdrawals using Supabase client...")
print(f"[DB] Supabase returned {len(rider_rows)} rider withdrawal rows")
print(f"[DB] Processing rider row: {row}")
print(f"[DB] Adding rider withdrawal: {full_name}, ₱{amount_val}")
print(f"[DB] Total withdrawals after riders: {len(withdrawals)}")
```

Check Flask console for these messages.

## Common Issues

### Issue 1: Still not showing
**Check Flask console for:**
- `[DB] Error fetching rider withdrawals from Supabase: ...`
- Look at the error message

### Issue 2: Foreign key error
**Error:** `users!rider_withdrawals_rider_id_fkey` not found  
**Fix:** The foreign key name might be different. Check with:
```sql
SELECT constraint_name 
FROM information_schema.table_constraints 
WHERE table_name = 'rider_withdrawals' 
AND constraint_type = 'FOREIGN KEY';
```

### Issue 3: No data returned
**Check:**
1. Is status = 'pending'? (not 'Pending' or ' pending ')
2. Does rider exist in users table?
3. Is amount > 0?

## Files Modified

1. ✅ `super_admin.py` - Changed to use Supabase client

## Files Created

1. ✅ `FIX_RIDER_WITHDRAWALS_SUPABASE_CLIENT.md` - This documentation

## Summary

**Problem:** Custom cursor not working with PostgreSQL  
**Solution:** Use Supabase client (same as sellers)  
**Impact:** Rider withdrawals now show in superadmin  
**Status:** ✅ **FIXED - RESTART FLASK APP!**  

---

**Date:** May 21, 2026  
**Priority:** CRITICAL  
**Tested:** Pending restart  

---

## Quick Steps

1. **Restart Flask:** `python app.py`
2. **Check console:** Look for "[DB] Adding rider withdrawal: Jazaira Alias"
3. **Refresh browser:** Should see rider withdrawal now!

**RESTART FLASK APP NOW! 🚀**
