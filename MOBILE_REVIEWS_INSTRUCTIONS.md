# 📱 Mobile App: Product Reviews Feature Instructions

## 🎯 Overview

Implement a product review system where buyers can rate and review products after delivery. Reviews are displayed on product pages and seller review pages.

---

## 🔄 Review Flow

```
1. Buyer places order
   ↓
2. Order is delivered
   ↓
3. "Rate Products" button appears
   ↓
4. Buyer clicks button
   ↓
5. Review modal opens with all products
   ↓
6. Buyer rates (1-5 stars) and adds comment
   ↓
7. Submit reviews
   ↓
8. Reviews saved to database
   ↓
9. Reviews appear on product page
```

---

## 📋 API Endpoints

### 1. Submit Reviews

**POST** `/api/reviews/submit`

**Request:**
```json
{
  "order_id": 123,
  "seller_id": 456,
  "items": [
    {
      "product_id": 789,
      "rating": 5,
      "comment": "Great product! Highly recommended."
    },
    {
      "product_id": 790,
      "rating": 4,
      "comment": "Good quality but a bit expensive."
    }
  ]
}
```

**Response (Success):**
```json
{
  "ok": true,
  "count": 2
}
```

**Response (Error):**
```json
{
  "ok": false,
  "error": "not_delivered"
}
```

**Validation Rules:**
- Order must belong to the buyer
- Order status must be 'delivered' or 'completed'
- Rating must be between 1-5
- Product must be in the order
- Can re-submit to update existing review

---

### 2. Get Product Reviews

**GET** `/api/product/reviews?product_id=789`

**Response:**
```json
{
  "ok": true,
  "product_id": 789,
  "average": 4.5,
  "total": 10,
  "counts": {
    "1": 0,
    "2": 1,
    "3": 2,
    "4": 3,
    "5": 4
  },
  "items": [
    {
      "buyer_name": "Juan Dela Cruz",
      "rating": 5,
      "comment": "Excellent product!",
      "created_at": "2026-04-15T10:30:00"
    },
    {
      "buyer_name": "Maria Santos",
      "rating": 4,
      "comment": "Good quality",
      "created_at": "2026-04-14T15:20:00"
    }
  ]
}
```

---

## 🗄️ Database Table

### product_reviews
```sql
CREATE TABLE product_reviews (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT NOT NULL,
    buyer_id INT NOT NULL,
    order_id INT NOT NULL,
    rating TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY (buyer_id, product_id, order_id)
);
```

**Key Points:**
- One review per buyer per product per order
- Rating: 1-5 stars (required)
- Comment: Optional text feedback
- Can update existing review (re-submit)

---

## 🎨 UI Design

### 1. Order Details Screen - Add Review Button

**Show button when:**
- Order status = 'delivered' or 'completed'
- Reviews not yet submitted (or allow re-submission)

```
┌─────────────────────────────┐
│  Order #12345               │
│  Status: Delivered          │
│                             │
│  [Product 1]                │
│  [Product 2]                │
│                             │
│  [★ Rate Products]          │
└─────────────────────────────┘
```

---

### 2. Review Modal/Screen

```
┌─────────────────────────────┐
│  Rate Your Products         │
├─────────────────────────────┤
│                             │
│  [Product Image]            │
│  Product Name               │
│  ★ ★ ★ ★ ★                  │
│  [Comment text area]        │
│                             │
│  ─────────────────────      │
│                             │
│  [Product Image]            │
│  Product Name               │
│  ★ ★ ★ ★ ☆                  │
│  [Comment text area]        │
│                             │
│  [Skip]  [Submit Reviews]   │
└─────────────────────────────┘
```

---

### 3. Product Page - Reviews Section

```
┌─────────────────────────────┐
│  Product Details            │
│  ...                        │
├─────────────────────────────┤
│  Customer Reviews           │
│                             │
│  ★★★★★ 4.5 (10 reviews)     │
│                             │
│  ★★★★★ (4) ████████ 40%     │
│  ★★★★☆ (3) ██████   30%     │
│  ★★★☆☆ (2) ████     20%     │
│  ★★☆☆☆ (1) ██       10%     │
│  ★☆☆☆☆ (0) ░        0%      │
│                             │
│  ─────────────────────      │
│                             │
│  Juan Dela Cruz             │
│  ★★★★★                      │
│  "Excellent product!"       │
│  April 15, 2026             │
│                             │
│  ─────────────────────      │
│                             │
│  Maria Santos               │
│  ★★★★☆                      │
│  "Good quality"             │
│  April 14, 2026             │
└─────────────────────────────┘
```

---

## 🔧 Implementation

### 1. Create Review Models

**File:** `lib/models/review.dart`

```dart
class Review {
  final int id;
  final int productId;
  final int buyerId;
  final int orderId;
  final int rating;
  final String? comment;
  final DateTime createdAt;
  
  Review({
    required this.id,
    required this.productId,
    required this.buyerId,
    required this.orderId,
    required this.rating,
    this.comment,
    required this.createdAt,
  });
  
  factory Review.fromJson(Map<String, dynamic> json) {
    return Review(
      id: json['id'],
      productId: json['product_id'],
      buyerId: json['buyer_id'],
      orderId: json['order_id'],
      rating: json['rating'],
      comment: json['comment'],
      createdAt: DateTime.parse(json['created_at']),
    );
  }
}

class ReviewSummary {
  final int productId;
  final double average;
  final int total;
  final Map<int, int> counts; // {1: 0, 2: 1, 3: 2, 4: 3, 5: 4}
  final List<ReviewItem> items;
  
  ReviewSummary({
    required this.productId,
    required this.average,
    required this.total,
    required this.counts,
    required this.items,
  });
  
  factory ReviewSummary.fromJson(Map<String, dynamic> json) {
    return ReviewSummary(
      productId: json['product_id'],
      average: (json['average'] as num).toDouble(),
      total: json['total'],
      counts: Map<int, int>.from(json['counts'].map(
        (key, value) => MapEntry(int.parse(key.toString()), value as int),
      )),
      items: (json['items'] as List)
          .map((item) => ReviewItem.fromJson(item))
          .toList(),
    );
  }
}

class ReviewItem {
  final String buyerName;
  final int rating;
  final String? comment;
  final DateTime? createdAt;
  
  ReviewItem({
    required this.buyerName,
    required this.rating,
    this.comment,
    this.createdAt,
  });
  
  factory ReviewItem.fromJson(Map<String, dynamic> json) {
    return ReviewItem(
      buyerName: json['buyer_name'],
      rating: json['rating'],
      comment: json['comment'],
      createdAt: json['created_at'] != null 
          ? DateTime.parse(json['created_at']) 
          : null,
    );
  }
}

class ReviewSubmission {
  final int productId;
  final int rating;
  final String? comment;
  
  ReviewSubmission({
    required this.productId,
    required this.rating,
    this.comment,
  });
  
  Map<String, dynamic> toJson() {
    return {
      'product_id': productId,
      'rating': rating,
      'comment': comment,
    };
  }
}
```

---

### 2. Create Review Service

**File:** `lib/services/review_service.dart`

```dart
import 'package:http/http.dart' as http;
import 'dart:convert';
import '../models/review.dart';

class ReviewService {
  final String baseUrl = 'YOUR_API_URL';
  
  /// Submit product reviews for an order
  Future<Map<String, dynamic>> submitReviews({
    required int orderId,
    required int sellerId,
    required List<ReviewSubmission> items,
  }) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/api/reviews/submit'),
        headers: {
          'Content-Type': 'application/json',
          'Cookie': 'session_cookie_here', // Include session
        },
        body: jsonEncode({
          'order_id': orderId,
          'seller_id': sellerId,
          'items': items.map((item) => item.toJson()).toList(),
        }),
      );
      
      final data = jsonDecode(response.body);
      
      if (response.statusCode == 200 && data['ok'] == true) {
        return data;
      } else {
        throw Exception(data['error'] ?? 'Failed to submit reviews');
      }
    } catch (e) {
      throw Exception('Error submitting reviews: $e');
    }
  }
  
  /// Get reviews for a product
  Future<ReviewSummary> getProductReviews(int productId) async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/api/product/reviews?product_id=$productId'),
        headers: {
          'Cookie': 'session_cookie_here', // Include session
        },
      );
      
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data['ok'] == true) {
          return ReviewSummary.fromJson(data);
        } else {
          throw Exception(data['error'] ?? 'Failed to fetch reviews');
        }
      } else {
        throw Exception('Failed to fetch reviews');
      }
    } catch (e) {
      throw Exception('Error fetching reviews: $e');
    }
  }
}
```

---

### 3. Create Star Rating Widget

**File:** `lib/widgets/star_rating.dart`

```dart
import 'package:flutter/material.dart';

class StarRating extends StatelessWidget {
  final int rating;
  final int maxRating;
  final double size;
  final Color color;
  final Color emptyColor;
  final Function(int)? onRatingChanged;
  
  const StarRating({
    Key? key,
    required this.rating,
    this.maxRating = 5,
    this.size = 24.0,
    this.color = const Color(0xFFF5A623),
    this.emptyColor = const Color(0xFFDDDDDD),
    this.onRatingChanged,
  }) : super(key: key);
  
  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: List.generate(maxRating, (index) {
        final starValue = index + 1;
        final isFilled = starValue <= rating;
        
        return GestureDetector(
          onTap: onRatingChanged != null 
              ? () => onRatingChanged!(starValue) 
              : null,
          child: Icon(
            isFilled ? Icons.star : Icons.star_border,
            size: size,
            color: isFilled ? color : emptyColor,
          ),
        );
      }),
    );
  }
}

// Display-only star rating (no interaction)
class StarRatingDisplay extends StatelessWidget {
  final double rating;
  final int maxRating;
  final double size;
  final Color color;
  final Color emptyColor;
  
  const StarRatingDisplay({
    Key? key,
    required this.rating,
    this.maxRating = 5,
    this.size = 16.0,
    this.color = const Color(0xFFF5A623),
    this.emptyColor = const Color(0xFFDDDDDD),
  }) : super(key: key);
  
  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: List.generate(maxRating, (index) {
        final starValue = index + 1;
        final isFilled = starValue <= rating.floor();
        final isHalf = !isFilled && starValue <= rating.ceil();
        
        return Icon(
          isFilled 
              ? Icons.star 
              : isHalf 
                  ? Icons.star_half 
                  : Icons.star_border,
          size: size,
          color: (isFilled || isHalf) ? color : emptyColor,
        );
      }),
    );
  }
}
```

---

### 4. Create Review Modal Screen

**File:** `lib/screens/reviews/review_modal_screen.dart`

```dart
import 'package:flutter/material.dart';
import '../../models/review.dart';
import '../../models/order.dart';
import '../../services/review_service.dart';
import '../../widgets/star_rating.dart';

class ReviewModalScreen extends StatefulWidget {
  final int orderId;
  final int sellerId;
  final List<OrderItem> items;
  
  const ReviewModalScreen({
    Key? key,
    required this.orderId,
    required this.sellerId,
    required this.items,
  }) : super(key: key);
  
  @override
  State<ReviewModalScreen> createState() => _ReviewModalScreenState();
}

class _ReviewModalScreenState extends State<ReviewModalScreen> {
  final _reviewService = ReviewService();
  final Map<int, int> _ratings = {}; // productId -> rating
  final Map<int, TextEditingController> _commentControllers = {};
  bool _isSubmitting = false;
  
  @override
  void initState() {
    super.initState();
    // Initialize controllers for each product
    for (var item in widget.items) {
      _commentControllers[item.productId] = TextEditingController();
      _ratings[item.productId] = 0; // Default no rating
    }
  }
  
  @override
  void dispose() {
    _commentControllers.values.forEach((controller) => controller.dispose());
    super.dispose();
  }
  
  Future<void> _submitReviews() async {
    // Validate at least one rating
    final validReviews = _ratings.entries
        .where((entry) => entry.value > 0)
        .toList();
    
    if (validReviews.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Please rate at least one product')),
      );
      return;
    }
    
    setState(() => _isSubmitting = true);
    
    try {
      final submissions = validReviews.map((entry) {
        final productId = entry.key;
        final rating = entry.value;
        final comment = _commentControllers[productId]?.text.trim();
        
        return ReviewSubmission(
          productId: productId,
          rating: rating,
          comment: comment?.isNotEmpty == true ? comment : null,
        );
      }).toList();
      
      await _reviewService.submitReviews(
        orderId: widget.orderId,
        sellerId: widget.sellerId,
        items: submissions,
      );
      
      if (mounted) {
        Navigator.of(context).pop(true); // Return true to indicate success
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Reviews submitted successfully!'),
            backgroundColor: Colors.green,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(e.toString()),
            backgroundColor: Colors.red,
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isSubmitting = false);
      }
    }
  }
  
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Rate Your Products'),
        actions: [
          TextButton(
            onPressed: _isSubmitting ? null : () => Navigator.of(context).pop(),
            child: Text('Skip'),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: EdgeInsets.all(16),
        child: Column(
          children: [
            ...widget.items.map((item) => _buildReviewItem(item)),
            SizedBox(height: 20),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _isSubmitting ? null : _submitReviews,
                style: ElevatedButton.styleFrom(
                  padding: EdgeInsets.symmetric(vertical: 16),
                ),
                child: _isSubmitting
                    ? SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                        ),
                      )
                    : Text('Submit Reviews'),
              ),
            ),
          ],
        ),
      ),
    );
  }
  
  Widget _buildReviewItem(OrderItem item) {
    return Card(
      margin: EdgeInsets.only(bottom: 16),
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                // Product Image
                ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: Image.network(
                    item.imageUrl ?? '',
                    width: 56,
                    height: 56,
                    fit: BoxFit.cover,
                    errorBuilder: (context, error, stackTrace) {
                      return Container(
                        width: 56,
                        height: 56,
                        color: Colors.grey[300],
                        child: Icon(Icons.image, color: Colors.grey),
                      );
                    },
                  ),
                ),
                SizedBox(width: 12),
                // Product Name
                Expanded(
                  child: Text(
                    item.productName,
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 14,
                    ),
                  ),
                ),
              ],
            ),
            SizedBox(height: 12),
            // Star Rating
            StarRating(
              rating: _ratings[item.productId] ?? 0,
              size: 32,
              onRatingChanged: (rating) {
                setState(() {
                  _ratings[item.productId] = rating;
                });
              },
            ),
            SizedBox(height: 12),
            // Comment TextField
            TextField(
              controller: _commentControllers[item.productId],
              decoration: InputDecoration(
                hintText: 'Write your feedback (optional)',
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(8),
                ),
              ),
              maxLines: 3,
              maxLength: 500,
            ),
          ],
        ),
      ),
    );
  }
}
```

---

### 5. Add Review Button to Order Details

**File:** `lib/screens/orders/order_details_screen.dart`

```dart
// Add this button in the order details screen
Widget _buildReviewButton(Order order) {
  // Only show if order is delivered or completed
  if (order.status != 'delivered' && order.status != 'completed') {
    return SizedBox.shrink();
  }
  
  return Padding(
    padding: EdgeInsets.all(16),
    child: SizedBox(
      width: double.infinity,
      child: ElevatedButton.icon(
        onPressed: () => _openReviewModal(order),
        icon: Icon(Icons.star),
        label: Text('Rate Products'),
        style: ElevatedButton.styleFrom(
          padding: EdgeInsets.symmetric(vertical: 16),
          backgroundColor: Colors.orange,
        ),
      ),
    ),
  );
}

Future<void> _openReviewModal(Order order) async {
  final result = await Navigator.push(
    context,
    MaterialPageRoute(
      builder: (context) => ReviewModalScreen(
        orderId: order.id,
        sellerId: order.sellerId,
        items: order.items,
      ),
    ),
  );
  
  // Refresh order details if reviews were submitted
  if (result == true) {
    _fetchOrderDetails();
  }
}
```

---

### 6. Display Reviews on Product Page

**File:** `lib/screens/products/product_reviews_section.dart`

```dart
import 'package:flutter/material.dart';
import '../../models/review.dart';
import '../../services/review_service.dart';
import '../../widgets/star_rating.dart';

class ProductReviewsSection extends StatefulWidget {
  final int productId;
  
  const ProductReviewsSection({
    Key? key,
    required this.productId,
  }) : super(key: key);
  
  @override
  State<ProductReviewsSection> createState() => _ProductReviewsSectionState();
}

class _ProductReviewsSectionState extends State<ProductReviewsSection> {
  final _reviewService = ReviewService();
  ReviewSummary? _reviewSummary;
  bool _isLoading = true;
  String? _error;
  
  @override
  void initState() {
    super.initState();
    _fetchReviews();
  }
  
  Future<void> _fetchReviews() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });
    
    try {
      final summary = await _reviewService.getProductReviews(widget.productId);
      setState(() {
        _reviewSummary = summary;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _error = e.toString();
        _isLoading = false;
      });
    }
  }
  
  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return Center(child: CircularProgressIndicator());
    }
    
    if (_error != null) {
      return Center(child: Text('Error loading reviews'));
    }
    
    if (_reviewSummary == null || _reviewSummary!.total == 0) {
      return Center(
        child: Padding(
          padding: EdgeInsets.all(32),
          child: Text('No reviews yet'),
        ),
      );
    }
    
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: EdgeInsets.all(16),
          child: Text(
            'Customer Reviews',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
            ),
          ),
        ),
        _buildRatingSummary(),
        Divider(),
        _buildRatingDistribution(),
        Divider(),
        _buildReviewsList(),
      ],
    );
  }
  
  Widget _buildRatingSummary() {
    return Padding(
      padding: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Row(
        children: [
          StarRatingDisplay(
            rating: _reviewSummary!.average,
            size: 24,
          ),
          SizedBox(width: 8),
          Text(
            '${_reviewSummary!.average.toStringAsFixed(1)} (${_reviewSummary!.total} reviews)',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
  
  Widget _buildRatingDistribution() {
    return Padding(
      padding: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Column(
        children: [5, 4, 3, 2, 1].map((star) {
          final count = _reviewSummary!.counts[star] ?? 0;
          final percentage = _reviewSummary!.total > 0
              ? (count / _reviewSummary!.total)
              : 0.0;
          
          return Padding(
            padding: EdgeInsets.symmetric(vertical: 4),
            child: Row(
              children: [
                Text('$star'),
                SizedBox(width: 4),
                Icon(Icons.star, size: 16, color: Colors.orange),
                SizedBox(width: 8),
                Expanded(
                  child: LinearProgressIndicator(
                    value: percentage,
                    backgroundColor: Colors.grey[300],
                    valueColor: AlwaysStoppedAnimation<Color>(Colors.orange),
                  ),
                ),
                SizedBox(width: 8),
                Text(
                  '${(percentage * 100).toStringAsFixed(0)}%',
                  style: TextStyle(fontSize: 12),
                ),
              ],
            ),
          );
        }).toList(),
      ),
    );
  }
  
  Widget _buildReviewsList() {
    return Column(
      children: _reviewSummary!.items.map((review) {
        return Card(
          margin: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          child: Padding(
            padding: EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      review.buyerName,
                      style: TextStyle(
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    if (review.createdAt != null)
                      Text(
                        _formatDate(review.createdAt!),
                        style: TextStyle(
                          fontSize: 12,
                          color: Colors.grey,
                        ),
                      ),
                  ],
                ),
                SizedBox(height: 8),
                StarRatingDisplay(
                  rating: review.rating.toDouble(),
                  size: 16,
                ),
                if (review.comment != null && review.comment!.isNotEmpty) ...[
                  SizedBox(height: 8),
                  Text(review.comment!),
                ],
              ],
            ),
          ),
        );
      }).toList(),
    );
  }
  
  String _formatDate(DateTime date) {
    return '${date.month}/${date.day}/${date.year}';
  }
}
```

---

## 🧪 Testing Checklist

- [ ] Review button appears on delivered orders
- [ ] Review modal opens with all products
- [ ] Star rating works (tap to select 1-5 stars)
- [ ] Comment field accepts text input
- [ ] Can skip without rating
- [ ] Cannot submit without at least one rating
- [ ] Submit button shows loading state
- [ ] Success message appears after submission
- [ ] Can re-submit to update reviews
- [ ] Reviews appear on product page
- [ ] Rating average calculated correctly
- [ ] Rating distribution shows percentages
- [ ] Review list sorted by date (newest first)

---

## 🎯 Quick Prompt for AI Assistant

```
Implement product review system in Flutter mobile app:

1. Create review models (Review, ReviewSummary, ReviewItem, ReviewSubmission)
2. Create ReviewService with:
   - submitReviews(orderId, sellerId, items)
   - getProductReviews(productId)
3. Create StarRating widget (interactive and display-only)
4. Create ReviewModalScreen with:
   - Product list with images
   - Star rating for each product (1-5)
   - Comment text field (optional)
   - Skip and Submit buttons
5. Add "Rate Products" button to order details (show when delivered/completed)
6. Create ProductReviewsSection widget with:
   - Rating summary (average + total)
   - Rating distribution (bar chart)
   - Review list (buyer name, stars, comment, date)

API Endpoints:
- POST /api/reviews/submit
  Request: {order_id, seller_id, items: [{product_id, rating, comment}]}
- GET /api/product/reviews?product_id=X
  Response: {average, total, counts, items}

Validation:
- Rating: 1-5 stars (required)
- Comment: Optional, max 500 chars
- Order must be delivered/completed
- One review per buyer per product per order

See MOBILE_REVIEWS_INSTRUCTIONS.md for complete implementation.
```

---

**Last Updated:** April 15, 2026
**Web Implementation:** ✅ Complete
**Mobile Implementation:** ⏳ Pending
