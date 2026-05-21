# 📱 Mobile App Status Update Instructions

## 🎯 Goal
Update the mobile app to use the simplified 5-status system (remove "accepted" status).

---

## ✅ What Changed in Web Backend

### OLD Flow (7 statuses):
```
pending → ready → accepted → in_transit → delivered → completed
```

### NEW Flow (5 statuses):
```
pending → ready → in_transit → delivered → completed
```

**Key Change:** When rider accepts order, status goes DIRECTLY to `in_transit` (no separate "accepted" status)

---

## 📋 Changes Needed in Mobile App

### 1. Update Status Constants

**File:** `lib/config/constants.dart` or wherever status constants are defined

**OLD:**
```dart
class OrderStatus {
  static const String pending = 'pending';
  static const String ready = 'ready';
  static const String accepted = 'accepted';  // ❌ REMOVE THIS
  static const String inTransit = 'in_transit';
  static const String delivered = 'delivered';
  static const String completed = 'completed';
  static const String cancelled = 'cancelled';
}
```

**NEW:**
```dart
class OrderStatus {
  static const String pending = 'pending';
  static const String ready = 'ready';
  static const String inTransit = 'in_transit';  // Accept goes here directly
  static const String delivered = 'delivered';
  static const String completed = 'completed';
  static const String cancelled = 'cancelled';
}
```

---

### 2. Update Rider Accept Function

**File:** `lib/services/order_service.dart` or similar

**OLD:**
```dart
Future<void> acceptOrder(int orderId) async {
  // Update to 'accepted' status
  await supabase
    .from('customer_orders')
    .update({'status': 'accepted', 'rider_id': riderId})
    .eq('id', orderId);
    
  await supabase
    .from('customer_order_items')
    .update({'status': 'accepted', 'rider_id': riderId})
    .eq('order_id', orderId);
}
```

**NEW:**
```dart
Future<void> acceptOrder(int orderId) async {
  // Accept = In Transit (rider is on the way)
  await supabase
    .from('customer_orders')
    .update({
      'status': 'in_transit',  // ✅ Changed from 'accepted'
      'rider_id': riderId,
      'rider_name': riderName,
      'rider_phone': riderPhone,
      'updated_at': DateTime.now().toIso8601String()
    })
    .eq('id', orderId)
    .eq('status', 'ready');  // Only accept if still ready
    
  await supabase
    .from('customer_order_items')
    .update({
      'status': 'in_transit',  // ✅ Changed from 'accepted'
      'rider_id': riderId
    })
    .eq('order_id', orderId)
    .eq('status', 'ready');
}
```

---

### 3. Remove "Mark Picked Up" Function

**File:** `lib/services/order_service.dart` or similar

**OLD:**
```dart
Future<void> markPickedUp(int orderId) async {
  // This function is NO LONGER NEEDED
  await supabase
    .from('customer_orders')
    .update({'status': 'in_transit'})
    .eq('id', orderId);
}
```

**NEW:**
```dart
// ❌ DELETE THIS FUNCTION - Accept already sets to in_transit
```

---

### 4. Update Rider Dashboard Tabs

**File:** `lib/screens/rider/rider_dashboard.dart` or similar

**OLD:**
```dart
tabs: [
  Tab(text: 'Available'),
  Tab(text: 'Accepted'),    // ❌ REMOVE THIS TAB
  Tab(text: 'In Transit'),
  Tab(text: 'Delivered'),
  Tab(text: 'Completed'),
]
```

**NEW:**
```dart
tabs: [
  Tab(text: 'Available'),   // ready orders
  Tab(text: 'In Transit'),  // in_transit orders (accepted + delivering)
  Tab(text: 'Delivered'),   // delivered orders
  Tab(text: 'Completed'),   // completed orders
]
```

---

### 5. Update Order Queries

**File:** `lib/services/order_service.dart` or similar

**OLD:**
```dart
// Get accepted orders
Future<List<Order>> getAcceptedOrders() async {
  final response = await supabase
    .from('customer_orders')
    .select()
    .eq('status', 'accepted')
    .eq('rider_id', riderId);
  return response.data;
}

// Get in-transit orders
Future<List<Order>> getInTransitOrders() async {
  final response = await supabase
    .from('customer_orders')
    .select()
    .eq('status', 'in_transit')
    .eq('rider_id', riderId);
  return response.data;
}
```

**NEW:**
```dart
// ❌ DELETE getAcceptedOrders() - no longer needed

// Get in-transit orders (includes what was "accepted" before)
Future<List<Order>> getInTransitOrders() async {
  final response = await supabase
    .from('customer_orders')
    .select()
    .eq('status', 'in_transit')  // This now includes accepted orders
    .eq('rider_id', riderId);
  return response.data;
}
```

---

### 6. Update Status Labels

**File:** `lib/utils/status_helper.dart` or similar

**OLD:**
```dart
String getStatusLabel(String status) {
  switch (status) {
    case 'pending': return 'Pending';
    case 'ready': return 'Ready for Pickup';
    case 'accepted': return 'Accepted';  // ❌ REMOVE
    case 'in_transit': return 'In Transit';
    case 'delivered': return 'Delivered';
    case 'completed': return 'Completed';
    case 'cancelled': return 'Cancelled';
    default: return status;
  }
}
```

**NEW:**
```dart
String getStatusLabel(String status) {
  switch (status) {
    case 'pending': return 'Pending';
    case 'ready': return 'Ready for Pickup';
    case 'in_transit': return 'In Transit';  // Accept goes here
    case 'delivered': return 'Delivered';
    case 'completed': return 'Completed';
    case 'cancelled': return 'Cancelled';
    default: return status;
  }
}
```

---

### 7. Update Status Colors

**File:** `lib/utils/status_helper.dart` or similar

**OLD:**
```dart
Color getStatusColor(String status) {
  switch (status) {
    case 'pending': return Colors.grey;
    case 'ready': return Colors.blue;
    case 'accepted': return Colors.green;  // ❌ REMOVE
    case 'in_transit': return Colors.purple;
    case 'delivered': return Colors.teal;
    case 'completed': return Colors.green;
    case 'cancelled': return Colors.red;
    default: return Colors.grey;
  }
}
```

**NEW:**
```dart
Color getStatusColor(String status) {
  switch (status) {
    case 'pending': return Colors.grey;
    case 'ready': return Colors.blue;
    case 'in_transit': return Colors.purple;  // Accept uses this color
    case 'delivered': return Colors.teal;
    case 'completed': return Colors.green;
    case 'cancelled': return Colors.red;
    default: return Colors.grey;
  }
}
```

---

### 8. Update Rider Order Card UI

**File:** `lib/widgets/rider_order_card.dart` or similar

**OLD:**
```dart
// Show "Mark Picked Up" button for accepted orders
if (order.status == 'accepted') {
  return ElevatedButton(
    onPressed: () => markPickedUp(order.id),
    child: Text('Mark Picked Up'),
  );
}

// Show "Mark Delivered" button for in-transit orders
if (order.status == 'in_transit') {
  return ElevatedButton(
    onPressed: () => markDelivered(order.id),
    child: Text('Mark Delivered'),
  );
}
```

**NEW:**
```dart
// Show "Mark Delivered" button for in-transit orders
if (order.status == 'in_transit') {
  return ElevatedButton(
    onPressed: () => markDelivered(order.id),
    child: Text('Mark Delivered'),
  );
}
// ❌ No more "Mark Picked Up" button
```

---

### 9. Update Mark Delivered Function

**File:** `lib/services/order_service.dart` or similar

**OLD:**
```dart
Future<void> markDelivered(int orderId) async {
  await supabase
    .from('customer_orders')
    .update({'status': 'delivered'})
    .eq('id', orderId)
    .eq('status', 'in_transit');  // Only if currently in_transit
}
```

**NEW:**
```dart
Future<void> markDelivered(int orderId) async {
  await supabase
    .from('customer_orders')
    .update({
      'status': 'delivered',
      'updated_at': DateTime.now().toIso8601String()
    })
    .eq('id', orderId)
    .in_('status', ['in_transit', 'in-transit']);  // Handle both formats
    
  await supabase
    .from('customer_order_items')
    .update({'status': 'delivered'})
    .eq('order_id', orderId)
    .in_('status', ['in_transit', 'in-transit']);
}
```

---

### 10. Update Real-time Listeners

**File:** `lib/services/realtime_service.dart` or similar

**OLD:**
```dart
// Listen for accepted orders
supabase
  .from('customer_orders:status=eq.accepted')
  .on('INSERT', (payload) {
    // Handle new accepted order
  })
  .subscribe();
```

**NEW:**
```dart
// Listen for in-transit orders (includes what was "accepted")
supabase
  .from('customer_orders:status=eq.in_transit')
  .on('INSERT', (payload) {
    // Handle new in-transit order
  })
  .subscribe();
```

---

## 🔍 Files to Search and Update

Use these search patterns to find all places that need updating:

### Search 1: Find "accepted" status references
```bash
grep -r "accepted" lib/
grep -r "'accepted'" lib/
grep -r '"accepted"' lib/
```

### Search 2: Find "mark picked up" or "pickup" functions
```bash
grep -ri "pickup" lib/
grep -ri "picked.up" lib/
grep -ri "markPickedUp" lib/
```

### Search 3: Find status constants
```bash
grep -r "OrderStatus" lib/
grep -r "class.*Status" lib/
```

### Search 4: Find status switch statements
```bash
grep -r "switch.*status" lib/
grep -r "case 'accepted'" lib/
```

---

## ✅ Testing Checklist

After making changes, test this flow:

### 1. Rider Accepts Order
- [ ] Order status changes from 'ready' to 'in_transit' (NOT 'accepted')
- [ ] Order appears in rider's "In Transit" tab
- [ ] Order appears in seller's "In Transit" tab
- [ ] rider_id, rider_name, rider_phone saved to order

### 2. Rider Delivers Order
- [ ] Order status changes from 'in_transit' to 'delivered'
- [ ] Order appears in "Delivered" tab
- [ ] Both tables updated (customer_orders and customer_order_items)

### 3. Check Database
```sql
-- Should NOT have any 'accepted' status
SELECT * FROM customer_orders WHERE status = 'accepted';
-- Should return 0 rows

-- Should have 'in_transit' instead
SELECT * FROM customer_orders WHERE status = 'in_transit';
```

### 4. Check UI
- [ ] No "Accepted" tab in rider dashboard
- [ ] No "Mark Picked Up" button
- [ ] "In Transit" tab shows orders immediately after accept
- [ ] Status badge shows "In Transit" (not "Accepted")

---

## 🚨 Common Issues

### Issue 1: Old "accepted" orders in database
**Problem:** Existing orders with 'accepted' status won't show up

**Solution:** Run migration to update old data:
```sql
-- Update old 'accepted' orders to 'in_transit'
UPDATE customer_orders 
SET status = 'in_transit' 
WHERE status = 'accepted';

UPDATE customer_order_items 
SET status = 'in_transit' 
WHERE status = 'accepted';
```

### Issue 2: API still returns "accepted"
**Problem:** Backend API might still use old status

**Solution:** Web backend already updated - just restart the server

### Issue 3: Cached data in app
**Problem:** App might cache old status values

**Solution:** Clear app cache or reinstall

---

## 📝 Summary of Changes

### Removed:
- ❌ "accepted" status constant
- ❌ "Accepted" tab in rider dashboard
- ❌ `markPickedUp()` function
- ❌ "Mark Picked Up" button
- ❌ `getAcceptedOrders()` query

### Changed:
- ✅ `acceptOrder()` now sets status to 'in_transit'
- ✅ "In Transit" tab shows orders immediately after accept
- ✅ Status labels and colors updated
- ✅ Real-time listeners updated

### Result:
- Simpler flow: ready → in_transit → delivered
- Fewer steps for rider
- Clearer status progression
- Consistent with web backend

---

## 🎯 Quick Prompt for AI Assistant

If you're using an AI assistant to help with the mobile app, use this prompt:

```
Update the Flutter mobile app to use simplified 5-status system:

OLD: pending → ready → accepted → in_transit → delivered → completed
NEW: pending → ready → in_transit → delivered → completed

Changes needed:
1. Remove "accepted" status constant
2. Update acceptOrder() to set status to 'in_transit' directly
3. Remove markPickedUp() function (no longer needed)
4. Remove "Accepted" tab from rider dashboard
5. Update all status queries, labels, and colors
6. Remove "Mark Picked Up" button from UI

The rider flow should be:
- See order in "Available" tab (status = ready)
- Click "Accept" → status becomes 'in_transit'
- Order moves to "In Transit" tab
- Click "Mark Delivered" → status becomes 'delivered'

Search for all references to 'accepted' status and update them.
```

---

**Last Updated:** April 14, 2026
**Web Backend:** Already updated ✅
**Mobile App:** Needs update ⏳
