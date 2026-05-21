# 🐍 Python Files and API Routes Documentation

## 📁 Python Files in Project

### 1. `app.py` - Main Application File
**Purpose:** Main Flask application with all core functionality

**Size:** ~16,000+ lines
**Blueprint:** Main app routes

---

### 2. `super_admin.py` - Super Admin Module
**Purpose:** Admin panel functionality (separate blueprint)

**Size:** ~3,500+ lines
**Blueprint:** `super_admin_bp` (mounted at `/admin`)

---

## 🗺️ Complete Route Map

### 📍 Main App Routes (`app.py`)

#### 🏠 Public Routes
```
GET  /                          - Landing page
GET  /login                     - Login page
POST /login                     - Login submission
GET  /signup                    - Signup page
POST /signup                    - Signup submission
GET  /logout                    - Logout
GET  /forgot                    - Forgot password page
POST /forgot                    - Forgot password submission
GET  /reset-password            - Reset password page
POST /reset-password            - Reset password submission
```

#### 🛍️ Buyer Routes
```
GET  /home                      - Buyer home page
GET  /home2                     - Alternative home page
GET  /search                    - Search page
GET  /product/<int:id>          - Product details
GET  /cart                      - Shopping cart
GET  /checkout                  - Checkout page
POST /checkout                  - Checkout submission
GET  /orders/ongoing            - Ongoing orders
GET  /orders/completed          - Completed orders
GET  /orders/cancelled          - Cancelled orders
GET  /profile                   - Buyer profile
GET  /wishlist                  - Wishlist
```

#### 🏪 Seller Routes
```
GET  /seller/dashboard          - Seller dashboard
GET  /seller/products           - Product management
GET  /seller/add-product        - Add product page
POST /seller/add-product        - Add product submission
GET  /seller/edit-product/<id>  - Edit product page
POST /seller/edit-product/<id>  - Edit product submission
GET  /seller/orders             - Seller orders
GET  /seller/earnings           - Seller earnings
GET  /seller/reviews            - Seller reviews
GET  /seller/settings           - Seller settings
POST /seller/settings           - Update seller settings
```

#### 🚴 Rider Routes
```
GET  /rider/dashboard           - Rider dashboard
GET  /rider/orders              - Rider orders
GET  /rider/earnings            - Rider earnings
GET  /rider/settings            - Rider settings
POST /rider/settings            - Update rider settings
```

---

### 🔌 API Endpoints (`app.py`)

#### 👤 User APIs
```
GET  /api/user/profile          - Get user profile
POST /api/user/update           - Update user profile
POST /api/user/change-password  - Change password
GET  /api/user/addresses        - Get user addresses
POST /api/user/addresses        - Add address
PUT  /api/user/addresses/<id>   - Update address
DELETE /api/user/addresses/<id> - Delete address
```

#### 🛒 Product APIs
```
GET  /api/products              - List products (with filters)
GET  /api/product/<int:id>      - Get product details
GET  /api/product/reviews       - Get product reviews
POST /api/reviews/submit        - Submit product reviews
GET  /api/search                - Search products
GET  /api/categories            - Get categories
```

#### 🛍️ Cart & Checkout APIs
```
GET  /api/cart                  - Get cart items
POST /api/cart/add              - Add to cart
POST /api/cart/update           - Update cart item
POST /api/cart/remove           - Remove from cart
POST /api/cart/clear            - Clear cart
POST /api/checkout              - Process checkout
POST /api/apply-promo           - Apply promo code
```

#### 📦 Order APIs (Buyer)
```
GET  /api/buyer/orders/ongoing      - Get ongoing orders
GET  /api/buyer/orders/completed    - Get completed orders
GET  /api/buyer/orders/cancelled    - Get cancelled orders
GET  /api/buyer/orders/details      - Get order details
POST /api/buyer/orders/cancel       - Cancel order
POST /api/buyer/orders/receive      - Confirm order received
```

#### 🏪 Seller APIs
```
GET  /api/seller/stats              - Seller dashboard stats
GET  /api/seller/products           - List seller products
POST /api/seller/products/add       - Add product
PUT  /api/seller/products/<id>      - Update product
DELETE /api/seller/products/<id>    - Delete product
GET  /api/seller/orders             - List seller orders
GET  /api/seller/orders-fast        - Fast order listing
POST /api/seller/orders/ready-bulk  - Mark orders ready
GET  /api/seller/earnings/balance   - Get earnings balance
POST /api/seller/earnings/withdraw  - Withdraw earnings
GET  /api/seller/earnings/withdrawals/history - Withdrawal history
GET  /api/seller/reviews/products   - Products with reviews
GET  /api/seller/reviews/list       - List product reviews
```

#### 🚴 Rider APIs
```
GET  /api/rider/stats                   - Rider dashboard stats
GET  /api/rider/orders                  - List rider orders
GET  /api/rider/orders/details          - Get order details
POST /api/rider/orders/accept           - Accept order (single)
POST /api/rider/orders/accept-bulk      - Accept orders (bulk)
POST /api/rider/orders/pickup           - Mark picked up (single)
POST /api/rider/orders/pickup-bulk      - Mark picked up (bulk) [DEPRECATED]
POST /api/rider/orders/deliver          - Mark delivered (single)
POST /api/rider/orders/deliver-bulk     - Mark delivered (bulk)
POST /api/rider/orders/upload-proof     - Upload delivery proof
GET  /api/rider/new-orders              - Get new orders count
GET  /api/rider/recent-deliveries       - Recent deliveries
GET  /api/rider/earnings/list           - Earnings list
GET  /api/rider/earnings/series         - Earnings chart data
GET  /api/rider/earnings/balance        - Earnings balance
POST /api/rider/earnings/withdraw       - Withdraw earnings
GET  /api/rider/earnings/withdrawals/history - Withdrawal history
GET  /api/rider/product-records/monthly - Monthly delivery records
```

#### 💬 Chat/Messaging APIs
```
# Buyer ↔ Seller Chat
GET  /buyer/chat/threads            - Get buyer chat threads
GET  /buyer/chat/thread             - Get specific conversation
POST /buyer/chat/send               - Send message
POST /buyer/chat/mark_read          - Mark messages as read

# Buyer ↔ Rider Chat
GET  /buyer/rider_chat/threads      - Get buyer-rider threads
GET  /buyer/rider_chat/thread       - Get rider conversation
POST /buyer/rider_chat/send         - Send message to rider
POST /buyer/rider_chat/mark_read    - Mark rider messages as read

# Seller ↔ Buyer Chat
GET  /seller/chat/threads           - Get seller chat threads
GET  /seller/chat/thread            - Get buyer conversation
POST /seller/chat/send              - Send message to buyer
POST /seller/chat/mark_read         - Mark buyer messages as read

# Seller ↔ Rider Chat
GET  /seller/rider_chat/threads     - Get seller-rider threads
GET  /seller/rider_chat/thread      - Get rider conversation
POST /seller/rider_chat/send        - Send message to rider
POST /seller/rider_chat/mark_read   - Mark rider messages as read

# Rider ↔ Buyer Chat
GET  /rider/chat/threads            - Get rider-buyer threads
GET  /rider/chat/thread             - Get buyer conversation
POST /rider/chat/send               - Send message to buyer
POST /rider/chat/mark_read          - Mark buyer messages as read

# Rider ↔ Seller Chat
GET  /rider/seller_chat/threads     - Get rider-seller threads
GET  /rider/seller_chat/thread      - Get seller conversation
POST /rider/seller_chat/send        - Send message to seller
POST /rider/seller_chat/mark_read   - Mark seller messages as read

# Realtime
GET  /api/messages/unread-count     - Get unread message count
GET  /api/messages/poll             - Poll for new messages
```

#### 🚨 Report User API
```
POST /api/report-user               - Report a user
```

#### 💰 Wishlist APIs
```
GET  /api/wishlist                  - Get wishlist items
POST /api/wishlist/add              - Add to wishlist
POST /api/wishlist/remove           - Remove from wishlist
```

#### 🏷️ Banner APIs
```
GET  /api/banners/active            - Get active banners (public)
```

---

### 🔐 Admin Routes (`super_admin.py`)

**Base Path:** `/admin`

#### 🔑 Auth Routes
```
GET  /admin/login                   - Admin login page
POST /admin/login                   - Admin login submission
GET  /admin/logout                  - Admin logout
```

#### 📊 Dashboard Routes
```
GET  /admin/                        - Redirect to dashboard
GET  /admin/dashboard               - Admin dashboard
GET  /admin/api/stats               - Dashboard statistics
```

#### 👥 User Management
```
GET  /admin/seller-approvals        - Seller approvals page
GET  /admin/rider-approvals         - Rider approvals page
GET  /admin/customer-management     - Customer management page
GET  /admin/api/users/pending       - List pending users
GET  /admin/api/users/list          - List users by status
GET  /admin/api/users/detail        - Get user details
POST /admin/api/users/approve       - Approve user
POST /admin/api/users/approve-all   - Approve all pending users
POST /admin/api/users/reject        - Reject user
POST /admin/api/customers/list      - List customers
POST /admin/api/customers/ban       - Ban customer
POST /admin/api/customers/unban     - Unban customer
```

#### 📦 Product Management
```
GET  /admin/product-approvals       - Product approvals page
GET  /admin/api/products/list       - List products
GET  /admin/api/products/detail     - Get product details
POST /admin/api/products/approve    - Approve product
POST /admin/api/products/reject     - Reject product
```

#### 🚨 Reported Accounts
```
GET  /admin/reported-accounts       - Reported accounts page
GET  /admin/api/reported-accounts   - List reported accounts
PUT  /admin/api/reported-accounts/<id> - Update report
DELETE /admin/api/reported-accounts/<id> - Delete report
POST /admin/api/reported-accounts/ban - Ban reported account
POST /admin/api/send-warning        - Send warning to user
GET  /admin/api/banned-accounts     - List banned accounts
POST /admin/api/banned-accounts/unban - Unban account
```

#### 💰 Commission Management
```
GET  /admin/commission              - Commission page
GET  /admin/api/commissions         - Get commission data
GET  /admin/api/commissions/monthly - Monthly commission data
GET  /admin/api/commissions/balance - Commission balance
POST /admin/api/commissions/withdraw - Withdraw commission
GET  /admin/api/commissions/withdrawals/history - Withdrawal history
```

#### 🎨 Banner Management
```
GET  /admin/upload-banner           - Upload banner page
POST /admin/api/banners/upload      - Upload banner
GET  /admin/api/banners/list        - List all banners
POST /admin/api/banners/<id>/toggle - Toggle banner active status
DELETE /admin/api/banners/<id>/delete - Delete banner
```

#### 📧 Email Testing
```
POST /admin/api/email/test          - Test email configuration
```

---

## 📋 Route Summary by Category

### By User Role:

**Public (No Auth):**
- Landing, Login, Signup, Forgot Password
- Product browsing, Search
- Active banners

**Buyer:**
- Home, Product details, Cart, Checkout
- Orders (ongoing, completed, cancelled)
- Profile, Wishlist
- Chat with sellers and riders
- Submit reviews
- Report users

**Seller:**
- Dashboard, Products, Orders
- Earnings, Reviews, Settings
- Chat with buyers and riders
- Report users

**Rider:**
- Dashboard, Orders, Earnings
- Settings
- Chat with buyers and sellers
- Report users

**Admin:**
- Dashboard, Statistics
- User approvals (sellers, riders)
- Product approvals
- Customer management
- Reported accounts & bans
- Commission management
- Banner management

---

## 🔍 How to Find Specific Routes

### Method 1: Search by Keyword
```bash
# In app.py
grep "@app.route" app.py | grep "keyword"

# In super_admin.py
grep "@super_admin_bp.route" super_admin.py | grep "keyword"
```

### Method 2: Search by HTTP Method
```bash
# Find all POST routes
grep '@app.route.*methods.*POST' app.py

# Find all GET routes (default)
grep '@app.route' app.py | grep -v 'methods'
```

### Method 3: Search by Path Pattern
```bash
# Find all API routes
grep '@app.route("/api' app.py

# Find all seller routes
grep '@app.route("/seller' app.py

# Find all rider routes
grep '@app.route("/rider' app.py

# Find all admin routes
grep '@super_admin_bp.route' super_admin.py
```

---

## 📊 Route Statistics

### app.py
- **Total Routes:** ~200+
- **API Endpoints:** ~150+
- **Page Routes:** ~50+

### super_admin.py
- **Total Routes:** ~40+
- **API Endpoints:** ~30+
- **Page Routes:** ~10+

---

## 🎯 Quick Reference for Mobile App Development

### Essential API Endpoints for Mobile:

#### Authentication
```
POST /login
POST /signup
POST /forgot
POST /reset-password
GET  /logout
```

#### Products & Search
```
GET  /api/products
GET  /api/product/<id>
GET  /api/product/reviews
GET  /api/search
GET  /api/categories
```

#### Cart & Checkout
```
GET  /api/cart
POST /api/cart/add
POST /api/cart/update
POST /api/cart/remove
POST /api/checkout
POST /api/apply-promo
```

#### Orders (Buyer)
```
GET  /api/buyer/orders/ongoing
GET  /api/buyer/orders/completed
GET  /api/buyer/orders/cancelled
GET  /api/buyer/orders/details
POST /api/buyer/orders/cancel
POST /api/buyer/orders/receive
```

#### Orders (Seller)
```
GET  /api/seller/orders
POST /api/seller/orders/ready-bulk
```

#### Orders (Rider)
```
GET  /api/rider/orders
POST /api/rider/orders/accept-bulk
POST /api/rider/orders/deliver-bulk
POST /api/rider/orders/upload-proof
```

#### Reviews
```
POST /api/reviews/submit
GET  /api/product/reviews
```

#### Chat
```
GET  /buyer/chat/threads
GET  /buyer/chat/thread
POST /buyer/chat/send
GET  /api/messages/unread-count
```

#### Report User
```
POST /api/report-user
```

#### Banners
```
GET  /api/banners/active
```

---

## 🔧 Route Naming Conventions

### Pattern 1: Page Routes
```
GET /{role}/{page}
Examples:
- /seller/dashboard
- /rider/orders
- /buyer/profile
```

### Pattern 2: API Routes
```
GET/POST/PUT/DELETE /api/{resource}/{action}
Examples:
- /api/products/list
- /api/cart/add
- /api/orders/cancel
```

### Pattern 3: Role-Specific APIs
```
GET/POST /api/{role}/{resource}/{action}
Examples:
- /api/seller/orders/ready-bulk
- /api/rider/orders/accept-bulk
- /api/buyer/orders/ongoing
```

### Pattern 4: Admin Routes
```
GET/POST /admin/{page}
GET/POST /admin/api/{resource}/{action}
Examples:
- /admin/dashboard
- /admin/api/users/approve
- /admin/api/products/list
```

---

## 📝 Notes

### Deprecated Routes:
- `/api/rider/orders/pickup-bulk` - Use accept-bulk instead (sets status to in_transit directly)

### Status Values:
- Order statuses: pending, ready, in_transit, delivered, completed, cancelled
- User statuses: pending, approved, rejected, banned
- Product statuses: pending, approved, rejected

### Authentication:
- Session-based authentication
- Role-based access control (buyer, seller, rider, admin)
- Protected routes require login

### Database:
- Supabase (PostgreSQL)
- Connection details in `.env` file
- See `DATABASE_CONNECTION_INFO.md` for details

---

## 🎯 Quick Prompt for Checking Routes

```
"Check the Python files (app.py and super_admin.py) and list all routes related to [FEATURE_NAME]"

Examples:
- "Check routes related to orders"
- "Check routes related to chat/messaging"
- "Check routes related to reviews"
- "Check routes related to earnings"
- "Check routes related to user management"
```

---

**Last Updated:** April 15, 2026
**Files:** app.py (~16,000 lines), super_admin.py (~3,500 lines)
**Total Routes:** ~240+
