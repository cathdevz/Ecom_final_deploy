# 🗄️ Database Connection Information

## 📊 Database Type: Supabase (PostgreSQL)

Ang system ay gumagamit ng **Supabase** - isang cloud-based PostgreSQL database with REST API.

---

## 🔗 Connection Details

### Supabase Project:
```
URL: https://lcifhdhhbdkuhqlnfkek.supabase.co
Project ID: lcifhdhhbdkuhqlnfkek
Region: Southeast Asia (likely)
```

### API Keys:
```python
# Public/Anon Key (for client-side)
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

# Service Role Key (for server-side, full access)
SUPABASE_SERVICE_ROLE = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

## 📁 Configuration Files

### 1. `.env` File
**Location:** `49/ito na talaga beh/.env`

```env
# Supabase Configuration
SUPABASE_URL=https://lcifhdhhbdkuhqlnfkek.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_SERVICE_ROLE=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### 2. `app.py` Configuration
**Location:** `49/ito na talaga beh/app.py` (Line ~155)

```python
# ------------------- Database Config (Supabase) -------------------
SUPABASE_URL = "https://lcifhdhhbdkuhqlnfkek.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
SUPABASE_SERVICE_ROLE = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

## 🔧 How It Works

### Python (Web Backend):
```python
from supabase import create_client

# Create client
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Query example
response = supabase.table('users').select('*').execute()
users = response.data
```

### Flutter (Mobile App):
```dart
import 'package:supabase_flutter/supabase_flutter.dart';

// Initialize
await Supabase.initialize(
  url: 'https://lcifhdhhbdkuhqlnfkek.supabase.co',
  anonKey: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...',
);

// Query example
final response = await Supabase.instance.client
  .from('users')
  .select()
  .execute();
```

---

## 📊 Database Tables

### Main Tables:

1. **users** - User accounts (buyers, sellers, riders, admin)
2. **products** - Product listings
3. **product_images** - Product photos
4. **customer_orders** - Order headers
5. **customer_order_items** - Order line items
6. **conversations** - Chat conversations
7. **messages** - Chat messages
8. **reported_accounts** - User reports
9. **commission_withdrawals** - Admin commission tracking
10. **admin_logs** - Admin activity logs

---

## 🌐 Access Methods

### 1. Supabase Dashboard (Web UI)
```
URL: https://supabase.com/dashboard/project/lcifhdhhbdkuhqlnfkek
Login: Use your Supabase account
```

**Features:**
- Table Editor (view/edit data)
- SQL Editor (run queries)
- Authentication settings
- Storage management
- API documentation

### 2. REST API
```
Base URL: https://lcifhdhhbdkuhqlnfkek.supabase.co/rest/v1/

Example:
GET https://lcifhdhhbdkuhqlnfkek.supabase.co/rest/v1/users?select=*
Headers:
  apikey: YOUR_SUPABASE_KEY
  Content-Type: application/json
```

### 3. Python Client
```python
from supabase import create_client

supabase = create_client(
    "https://lcifhdhhbdkuhqlnfkek.supabase.co",
    "YOUR_SUPABASE_KEY"
)

# Select
data = supabase.table('users').select('*').execute()

# Insert
supabase.table('users').insert({'email': 'test@example.com'}).execute()

# Update
supabase.table('users').update({'status': 'active'}).eq('id', 1).execute()

# Delete
supabase.table('users').delete().eq('id', 1).execute()
```

### 4. Direct PostgreSQL Connection
```
Host: db.lcifhdhhbdkuhqlnfkek.supabase.co
Port: 5432
Database: postgres
User: postgres
Password: [Your Supabase DB Password]
```

**Note:** You need to get the database password from Supabase Dashboard → Settings → Database

---

## 🔐 Security

### API Keys:

**Anon Key (Public):**
- ✅ Safe to use in client-side code (mobile app, web frontend)
- ✅ Respects Row Level Security (RLS) policies
- ❌ Limited permissions

**Service Role Key (Private):**
- ❌ NEVER expose in client-side code
- ✅ Use only in backend/server code
- ✅ Full database access (bypasses RLS)

### Row Level Security (RLS):
Supabase uses PostgreSQL RLS to control data access:

```sql
-- Example: Users can only see their own data
CREATE POLICY "Users can view own data"
ON users FOR SELECT
USING (auth.uid() = id);
```

---

## 📱 Mobile App Configuration

### Flutter Setup:

**File:** `lib/main.dart`

```dart
import 'package:supabase_flutter/supabase_flutter.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  
  await Supabase.initialize(
    url: 'https://lcifhdhhbdkuhqlnfkek.supabase.co',
    anonKey: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...',
  );
  
  runApp(MyApp());
}

// Access anywhere in app
final supabase = Supabase.instance.client;
```

**Dependencies:** `pubspec.yaml`
```yaml
dependencies:
  supabase_flutter: ^2.0.0
```

---

## 🔍 How to View Database

### Option 1: Supabase Dashboard (Easiest)

1. Go to https://supabase.com/dashboard
2. Login with your account
3. Select project: `lcifhdhhbdkuhqlnfkek`
4. Click "Table Editor" in sidebar
5. Select table to view/edit

### Option 2: SQL Editor

1. In Supabase Dashboard
2. Click "SQL Editor"
3. Run queries:

```sql
-- View all users
SELECT * FROM users LIMIT 10;

-- View recent orders
SELECT * FROM customer_orders 
ORDER BY created_at DESC 
LIMIT 20;

-- Count orders by status
SELECT status, COUNT(*) 
FROM customer_orders 
GROUP BY status;
```

### Option 3: pgAdmin (Desktop Tool)

1. Download pgAdmin: https://www.pgadmin.org/
2. Add new server:
   - Host: `db.lcifhdhhbdkuhqlnfkek.supabase.co`
   - Port: `5432`
   - Database: `postgres`
   - Username: `postgres`
   - Password: [Get from Supabase Dashboard]

### Option 4: VS Code Extension

1. Install "PostgreSQL" extension
2. Connect using connection string:
```
postgresql://postgres:[PASSWORD]@db.lcifhdhhbdkuhqlnfkek.supabase.co:5432/postgres
```

---

## 🚀 Quick Database Queries

### Check Connection:
```python
# Python
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
response = supabase.table('users').select('count').execute()
print(f"Total users: {len(response.data)}")
```

### View Tables:
```sql
-- SQL
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public';
```

### Check Order Status:
```sql
SELECT 
    status,
    COUNT(*) as count
FROM customer_orders
GROUP BY status;
```

---

## 🔧 Troubleshooting

### Issue 1: Connection Failed
**Error:** `Connection refused` or `Timeout`

**Solutions:**
- Check internet connection
- Verify Supabase URL is correct
- Check if Supabase project is active (not paused)

### Issue 2: Authentication Failed
**Error:** `401 Unauthorized` or `Invalid API key`

**Solutions:**
- Verify SUPABASE_KEY is correct
- Check if key has expired
- Regenerate key in Supabase Dashboard

### Issue 3: Permission Denied
**Error:** `403 Forbidden` or `Row level security policy violation`

**Solutions:**
- Check RLS policies in Supabase Dashboard
- Use SERVICE_ROLE key for admin operations
- Verify user is authenticated

### Issue 4: Table Not Found
**Error:** `relation "table_name" does not exist`

**Solutions:**
- Check table name spelling
- Verify table exists in Supabase Dashboard
- Run migrations if needed

---

## 📊 Database Backup

### Automatic Backups:
Supabase automatically backs up your database daily.

**View backups:**
1. Supabase Dashboard
2. Settings → Database
3. Backups tab

### Manual Backup:
```bash
# Using pg_dump
pg_dump -h db.lcifhdhhbdkuhqlnfkek.supabase.co \
        -U postgres \
        -d postgres \
        -F c \
        -f backup.dump
```

---

## 🌍 Environment Variables

### Development:
```env
SUPABASE_URL=https://lcifhdhhbdkuhqlnfkek.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Production:
Same as development (Supabase handles environment separation via RLS policies)

---

## 📞 Support

### Supabase Documentation:
- Main Docs: https://supabase.com/docs
- Python Client: https://supabase.com/docs/reference/python
- Flutter Client: https://supabase.com/docs/reference/dart

### Get Help:
- Supabase Discord: https://discord.supabase.com
- GitHub Issues: https://github.com/supabase/supabase

---

## 🎯 Summary

### Database Type:
**Supabase (PostgreSQL)**

### Connection:
```
URL: https://lcifhdhhbdkuhqlnfkek.supabase.co
API Key: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Access:
- ✅ Web Dashboard (easiest)
- ✅ REST API
- ✅ Python Client
- ✅ Flutter Client
- ✅ Direct PostgreSQL

### Configuration Files:
- `.env` - Environment variables
- `app.py` - Python backend config
- `lib/main.dart` - Flutter mobile config

---

**Last Updated:** April 14, 2026
**Database:** Supabase (PostgreSQL)
**Project ID:** lcifhdhhbdkuhqlnfkek
