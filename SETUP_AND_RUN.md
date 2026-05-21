# 🚀 Setup and Run Guide

## ✅ Prerequisites

- Python 3.8+ installed
- pip (Python package manager)
- Git (optional, for version control)

---

## 📦 Installation Steps

### Step 1: Install Dependencies

Navigate to the project directory and install all required packages:

```bash
pip install -r requirements.txt
```

**What this does:**
- Installs Flask and all web framework dependencies
- Installs Supabase client for database connection
- Installs Flask-SocketIO for real-time updates
- Installs all other required packages

**Expected output:**
```
Successfully installed bcrypt-4.0.1 bidict-0.23.1 click-8.1.7 ... flask-socketio-5.3.5 ...
```

---

### Step 2: Configure Environment Variables

Create a `.env` file in the project root with your Supabase credentials:

```bash
# .env file
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_key_here
FLASK_ENV=development
FLASK_DEBUG=True
```

**Where to get these:**
1. Go to [Supabase Dashboard](https://app.supabase.com)
2. Select your project
3. Go to Settings → API
4. Copy the URL and anon key

---

### Step 3: Run the Application

```bash
python app.py
```

**Expected output:**
```
[APP STARTUP] Flask app loaded at 2026-05-20 22:58:17.033076
============================================================
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

**Access the app:**
- Open browser: `http://localhost:5000`
- Or: `http://127.0.0.1:5000`

---

## 🔧 Troubleshooting

### Issue 1: ModuleNotFoundError: No module named 'flask_socketio'

**Solution:**
```bash
pip install -r requirements.txt
```

This installs all missing dependencies.

---

### Issue 2: Connection refused (Supabase)

**Solution:**
1. Check `.env` file has correct SUPABASE_URL and SUPABASE_KEY
2. Verify internet connection
3. Check Supabase project is active

---

### Issue 3: Port 5000 already in use

**Solution:**
```bash
# Use a different port
python app.py --port 5001
```

Or kill the process using port 5000:
```bash
# Windows
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Mac/Linux
lsof -i :5000
kill -9 <PID>
```

---

### Issue 4: Database connection errors

**Solution:**
1. Check `.env` file credentials
2. Verify Supabase project is running
3. Check network connectivity
4. Look at logs for specific error messages

---

## 📋 Project Structure

```
ecom_final-webby-main/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── .env                      # Environment variables (create this)
├── templates/                # HTML templates
│   ├── seller_orders.html
│   ├── seller_dashboard.html
│   └── ...
├── static/                   # CSS, JS, images
│   ├── css/
│   ├── js/
│   └── uploads/
├── js_file/                  # JavaScript files
│   ├── seller_orders.js
│   ├── seller_orders_realtime.js
│   └── ...
└── supabase/                 # Supabase functions
```

---

## 🎯 Key Features

### For Sellers
- View pending orders
- Mark orders as ready
- Track order status in real-time
- Chat with buyers and riders
- View earnings and reviews

### For Riders
- View available orders
- Accept orders
- Mark as picked up
- Mark as delivered
- Upload proof of delivery

### For Buyers
- Place orders
- Track order status
- Chat with sellers and riders
- Leave reviews
- View order history

---

## 🔄 Order Status Flow

```
1. Buyer places order → Status: pending
2. Seller marks ready → Status: ready
3. Rider accepts → Status: in_transit
4. Rider delivers → Status: delivered ✅ FIXED
5. System confirms → Status: completed
```

---

## 📊 Database

The app uses **Supabase** (PostgreSQL) for data storage.

**Main tables:**
- `users` - Buyers, sellers, riders
- `products` - Product catalog
- `customer_orders` - Orders
- `customer_order_items` - Order items
- `conversations` - Chat messages
- `seller_withdrawals` - Seller earnings
- `rider_withdrawals` - Rider earnings

---

## 🧪 Testing the Fix

### Test Complete Order Flow

1. **Login as Seller**
   - Go to http://localhost:5000/login
   - Enter seller credentials

2. **Create Test Order**
   - As buyer, place an order

3. **Mark Ready**
   - Seller marks order as ready
   - Check status updates to "ready"

4. **Rider Accepts**
   - Rider accepts order
   - Check status updates to "in_transit"

5. **Rider Delivers** ✅ **THIS IS THE FIX**
   - Rider marks as delivered
   - **Verify:** Seller dashboard shows "Delivered" (not "In Transit")
   - **Verify:** Order moves to "Delivered" tab

---

## 📝 Important Files Modified

- `app.py` - Backend order status logic (5 fixes applied)
- `SELLER_ORDER_STATUS_FIX.md` - Complete fix documentation
- `TECHNICAL_EXPLANATION.md` - Technical details

---

## 🚀 Deployment

### For Production

1. **Set environment variables:**
   ```bash
   export FLASK_ENV=production
   export FLASK_DEBUG=False
   ```

2. **Use a production server:**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

3. **Use a reverse proxy (nginx/Apache)**
   - Configure SSL/TLS
   - Set up load balancing
   - Configure caching

---

## 📞 Support

If you encounter issues:

1. **Check logs** - Look for error messages in console
2. **Check `.env`** - Verify Supabase credentials
3. **Check database** - Verify Supabase project is active
4. **Check network** - Verify internet connection
5. **Read documentation** - Check SELLER_ORDER_STATUS_FIX.md

---

## 📚 Additional Resources

- [Flask Documentation](https://flask.palletsprojects.com/)
- [Supabase Documentation](https://supabase.com/docs)
- [Flask-SocketIO Documentation](https://flask-socketio.readthedocs.io/)
- [Python Documentation](https://docs.python.org/3/)

---

**Last Updated:** May 20, 2026
**Status:** ✅ READY TO USE
