# ⭐ Product Rating & Re-Rating Logic

## 🎯 Overview

The product rating system allows buyers to rate and review products after delivery. Buyers can also UPDATE their reviews by re-submitting.

---

## 🗄️ Database Schema

### product_reviews Table
```sql
CREATE TABLE product_reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    buyer_id INT NOT NULL,
    order_id INT NOT NULL,
    rating TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_buyer_product_order (buyer_id, product_id, order_id)
);
```

### Key Points:
- **UNIQUE KEY:** `(buyer_id, product_id, order_id)`
- This means: **One review per buyer per product per order**
- Rating: 1-5 stars (required)
- Comment: Optional text

---

## 🔄 Rating Logic Flow

### 1️⃣ First Time Rating

```
Buyer orders Product A (Order #123)
   ↓
Order is delivered
   ↓
Buyer clicks "Rate Products"
   ↓
Buyer rates Product A: 5 stars + "Great product!"
   ↓
Submit Review
   ↓
INSERT INTO product_reviews
   (product_id=A, buyer_id=1, order_id=123, rating=5, comment="Great product!")
   ↓
Review saved ✅
```

**SQL Query:**
```sql
INSERT INTO product_reviews (product_id, buyer_id, order_id, rating, comment)
VALUES (A, 1, 123, 5, 'Great product!')
```

---

### 2️⃣ Re-Rating (Update Existing Review)

```
Buyer wants to change their review
   ↓
Buyer clicks "Rate Products" again
   ↓
Buyer changes rating: 4 stars + "Good but expensive"
   ↓
Submit Review
   ↓
INSERT ... ON DUPLICATE KEY UPDATE
   ↓
Existing review is UPDATED (not duplicated)
   ↓
Review updated ✅
```

**SQL Query:**
```sql
INSERT INTO product_reviews (product_id, buyer_id, order_id, rating, comment)
VALUES (A, 1, 123, 4, 'Good but expensive')
ON DUPLICATE KEY UPDATE 
    rating = VALUES(rating),
    comment = VALUES(comment)
```

**What happens:**
- MySQL checks the UNIQUE KEY `(buyer_id=1, product_id=A, order_id=123)`
- If exists → UPDATE the existing row
- If not exists → INSERT new row

---

## 🔑 Key Mechanism: ON DUPLICATE KEY UPDATE

### How it works:

```sql
INSERT INTO product_reviews (product_id, buyer_id, order_id, rating, comment)
VALUES (%s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE 
    rating = VALUES(rating), 
    comment = VALUES(comment)
```

**Explanation:**
1. Try to INSERT a new review
2. If UNIQUE KEY conflict (same buyer + product + order)
3. Instead of error, UPDATE the existing row
4. Set `rating` and `comment` to the new values

**Result:**
- ✅ First submission → Creates new review
- ✅ Re-submission → Updates existing review
- ❌ No duplicate reviews

---

## 📋 Validation Rules

### Before Accepting Review:

1. **User must be logged in**
   ```python
   buyer = get_current_buyer()
   if not buyer:
       return error("unauthorized")
   ```

2. **Order must belong to buyer**
   ```python
   cursor.execute(
       "SELECT status FROM customer_orders WHERE id=%s AND buyer_id=%s",
       (order_id, buyer_id)
   )
   if not row:
       return error("not_found")
   ```

3. **Order must be delivered or completed**
   ```python
   cursor.execute(
       "SELECT status FROM customer_order_items WHERE order_id=%s"
   )
   all_ok = all(status in ('delivered', 'completed') for status in statuses)
   if not all_ok:
       return error("not_delivered")
   ```

4. **Product must be in the order**
   ```python
   cursor.execute(
       "SELECT product_id FROM customer_order_items WHERE order_id=%s"
   )
   allowed_pids = {product_id for product_id in results}
   
   if product_id not in allowed_pids:
       skip  # Don't allow rating products not in order
   ```

5. **Rating must be 1-5**
   ```python
   rating = int(rating)
   if rating < 1 or rating > 5:
       skip
   ```

---

## 🎯 Use Cases

### Case 1: First Time Rating
```
Buyer: John
Order: #123
Product: Blue Shirt
Action: Rate 5 stars

Result: New review created
Database: 1 row inserted
```

### Case 2: Update Rating (Re-rate)
```
Buyer: John
Order: #123
Product: Blue Shirt
Action: Change to 4 stars

Result: Existing review updated
Database: 1 row updated (not inserted)
```

### Case 3: Multiple Products in One Order
```
Buyer: John
Order: #123
Products: Blue Shirt, Red Pants, Black Shoes
Action: Rate all 3 products

Result: 3 reviews created
Database: 3 rows inserted
```

### Case 4: Re-rate Only One Product
```
Buyer: John
Order: #123
Products: Blue Shirt (already rated 5★), Red Pants (already rated 4★)
Action: Change Blue Shirt to 3 stars

Result: Blue Shirt review updated, Red Pants unchanged
Database: 1 row updated
```

### Case 5: Same Product in Different Orders
```
Buyer: John
Order #123: Blue Shirt → Rate 5 stars
Order #456: Blue Shirt (bought again) → Rate 3 stars

Result: 2 separate reviews (different orders)
Database: 2 rows (different order_id)
```

---

## 🔍 How Average Rating is Calculated

### When displaying product rating:

```sql
SELECT 
    AVG(rating) as average,
    COUNT(*) as total
FROM product_reviews
WHERE product_id = ?
```

**Example:**
```
Product: Blue Shirt
Reviews:
- John (Order #123): 5 stars
- Maria (Order #456): 4 stars
- Pedro (Order #789): 5 stars

Average: (5 + 4 + 5) / 3 = 4.67 stars
Total: 3 reviews
```

### Rating Distribution:
```sql
SELECT 
    rating,
    COUNT(*) as count
FROM product_reviews
WHERE product_id = ?
GROUP BY rating
```

**Example:**
```
5 stars: 2 reviews (67%)
4 stars: 1 review (33%)
3 stars: 0 reviews (0%)
2 stars: 0 reviews (0%)
1 star: 0 reviews (0%)
```

---

## 🚫 What's NOT Allowed

### ❌ Cannot rate same product twice in same order
```
Buyer: John
Order: #123
Product: Blue Shirt

First rating: 5 stars ✅
Second rating: 4 stars → UPDATES first rating (not duplicate)
```

### ❌ Cannot rate product not in order
```
Buyer: John
Order: #123 (contains Blue Shirt only)
Try to rate: Red Pants

Result: Skipped (not in order)
```

### ❌ Cannot rate before delivery
```
Buyer: John
Order: #123
Status: pending / ready / in_transit

Try to rate: Error "not_delivered"
```

### ❌ Cannot rate other buyer's order
```
Buyer: John
Order: #123 (belongs to Maria)

Try to rate: Error "not_found"
```

---

## 📱 Mobile App Implementation

### Step 1: Check if order can be reviewed
```dart
bool canReview(Order order) {
  return order.status == 'delivered' || order.status == 'completed';
}
```

### Step 2: Submit review
```dart
Future<void> submitReview({
  required int orderId,
  required int productId,
  required int rating,
  String? comment,
}) async {
  final response = await http.post(
    Uri.parse('$baseUrl/api/reviews/submit'),
    body: jsonEncode({
      'order_id': orderId,
      'items': [
        {
          'product_id': productId,
          'rating': rating,
          'comment': comment,
        }
      ],
    }),
  );
  
  // If review already exists, it will be updated automatically
}
```

### Step 3: Check if already reviewed
```dart
// You can track this locally or fetch from API
bool hasReviewed(int orderId, int productId) {
  // Check if review exists for this order + product
  // If yes, show "Update Review" instead of "Rate Product"
}
```

---

## 🔄 Re-Rating Flow (Mobile)

### UI Flow:
```
1. Order Details Screen
   ↓
2. Show "Rate Products" button (if delivered/completed)
   ↓
3. User clicks button
   ↓
4. Check if already reviewed:
   - If NO → Show "Rate Products" modal
   - If YES → Show "Update Review" modal (pre-filled with existing rating)
   ↓
5. User changes rating/comment
   ↓
6. Submit (same API endpoint)
   ↓
7. Backend automatically updates existing review
   ↓
8. Show success message
```

### Code Example:
```dart
// Check if already reviewed
Future<Review?> getExistingReview(int orderId, int productId) async {
  // Fetch from local storage or API
  // Return existing review if found
}

// Show review modal
Future<void> showReviewModal(Order order, Product product) async {
  final existingReview = await getExistingReview(order.id, product.id);
  
  showDialog(
    context: context,
    builder: (context) => ReviewModal(
      order: order,
      product: product,
      existingRating: existingReview?.rating,
      existingComment: existingReview?.comment,
      isUpdate: existingReview != null,
    ),
  );
}
```

---

## 📊 Summary

### Key Points:
1. ✅ **One review per buyer per product per order**
2. ✅ **Re-rating updates existing review** (no duplicates)
3. ✅ **Uses `ON DUPLICATE KEY UPDATE`** mechanism
4. ✅ **Can only rate delivered/completed orders**
5. ✅ **Can only rate products in the order**
6. ✅ **Rating: 1-5 stars (required)**
7. ✅ **Comment: Optional text**
8. ✅ **Same product in different orders = separate reviews**

### Database Constraint:
```sql
UNIQUE KEY uniq_buyer_product_order (buyer_id, product_id, order_id)
```

This ensures:
- No duplicate reviews
- Automatic update on re-submission
- Clean data integrity

---

## 🎯 Quick Reference

### Can Re-rate?
✅ YES - Same buyer, same product, same order → Updates existing review

### Multiple Reviews?
✅ YES - Same buyer, same product, DIFFERENT orders → Separate reviews

### Rate Before Delivery?
❌ NO - Must be delivered or completed

### Rate Product Not in Order?
❌ NO - Must be in the order

### Rating Range?
✅ 1-5 stars only

### Comment Required?
❌ NO - Optional

---

**Last Updated:** April 15, 2026
**Mechanism:** MySQL `ON DUPLICATE KEY UPDATE`
**Constraint:** `UNIQUE KEY (buyer_id, product_id, order_id)`
