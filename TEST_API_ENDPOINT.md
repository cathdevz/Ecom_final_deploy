# Test API Endpoint

## Check if Flask App is Running with Updated Code

### Step 1: Restart Flask App

**IMPORTANTE: Kailangan i-restart ang Flask app para ma-load ang updated code!**

```bash
# Stop current Flask app
# Press Ctrl+C in the terminal where Flask is running

# Then start again
python app.py
```

### Step 2: Test API Endpoint

Open your browser and go to:

```
http://localhost:5000/super-admin/api/withdrawals/pending
```

Or use curl:

```bash
curl http://localhost:5000/super-admin/api/withdrawals/pending
```

**Expected Response:**

```json
{
  "success": true,
  "data": [
    {
      "withdrawal_id": "rider_1",
      "user_id": 56,
      "amount": 200.00,
      "full_name": "Jazaira Alias",
      "email": "jazairaalias@gmail.com",
      "role": "rider",
      "requested_at": "2026-05-20 19:05:28.767828+00",
      ...
    }
  ]
}
```

### Step 3: Check Flask Console

Look for these messages in Flask console:

```
[DB] Attempting to connect to Supabase...
[DB] ✅ Supabase connection successful!
```

Or check for errors:

```
[DB] Error fetching rider withdrawals: ...
```

### Step 4: Test in Browser

1. Go to: http://localhost:5000/super-admin/login
2. Login
3. Click "Withdrawal Approvals"
4. Open Browser Console (F12)
5. Look for:
   - `apiBasePath: /super-admin`
   - API call to `/super-admin/api/withdrawals/pending`
   - Response data

### Common Issues

#### Issue 1: Flask Not Restarted
**Symptom:** Old code still running  
**Fix:** Stop Flask (Ctrl+C) and start again

#### Issue 2: Wrong Port
**Symptom:** Can't connect to API  
**Fix:** Check if Flask is running on port 5000

#### Issue 3: API Returns Empty
**Symptom:** `{"success": true, "data": []}`  
**Fix:** Check database query (already fixed in super_admin.py)

#### Issue 4: CORS Error
**Symptom:** Browser console shows CORS error  
**Fix:** Make sure you're accessing from same domain

### Debug Steps

1. **Check if Flask is running:**
   ```bash
   ps aux | grep python
   ```

2. **Check Flask logs:**
   Look at terminal where Flask is running

3. **Test database query directly:**
   Run the SQL query in Supabase SQL Editor (already tested - works!)

4. **Test API endpoint:**
   ```bash
   curl http://localhost:5000/super-admin/api/withdrawals/pending
   ```

5. **Check browser console:**
   F12 → Console tab → Look for errors

---

## Summary

**Most likely issue:** Flask app not restarted

**Solution:**
1. Stop Flask (Ctrl+C)
2. Start Flask (`python app.py`)
3. Refresh browser
4. Should work now!

**Status:** Waiting for Flask restart
