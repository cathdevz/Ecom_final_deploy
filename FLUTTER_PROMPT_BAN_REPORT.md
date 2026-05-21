# Flutter App - Ban & Report System Implementation

## Overview

Implement a ban and report system using two separate Supabase tables:
1. `reported_accounts` - For user reports/complaints
2. `ban_account` - For actual bans issued by admin

---

## Database Connection

**Supabase URL**: `https://lcifhdhhbdkuhqlnfkek.supabase.co`

Both tables are in the same Supabase database. The app connects directly to Supabase (no backend API needed for these features).

---

## Two-Table System Explained

### Table 1: `reported_accounts`
- **Purpose**: Store user complaints/reports
- **Who uses it**: All users (buyers, sellers, riders)
- **Action**: User reports another user
- **Result**: Creates a report, does NOT ban the user

### Table 2: `ban_account`
- **Purpose**: Store actual bans
- **Who uses it**: Admin only (through web dashboard)
- **Action**: Admin reviews reports and decides to ban
- **Result**: User is banned and cannot login

### Flow:
```
User A reports User B → Insert into reported_accounts
User C reports User B → Insert into reported_accounts
User D reports User B → Insert into reported_accounts
                ↓
Admin reviews reports on web dashboard
                ↓
Admin clicks "Ban" → Insert into ban_account + Update users.status = 'banned'
                ↓
User B tries to login → Check users.status → Show ban message
```

---

## Implementation Requirements

### 1. Report User Feature

**When to show**: 
- In chat/message screens
- In user profile screens
- In order details (report seller/rider)

**UI**: Add "Report User" button or menu item

**Code**:
```dart
Future<void> reportUser({
  required int reportedUserId,
  required String reason,
  String? description,
}) async {
  try {
    final currentUserId = supabase.auth.currentUser?.id;
    
    if (currentUserId == null) {
      throw Exception('User not logged in');
    }
    
    // Insert into reported_accounts table
    await supabase.from('reported_accounts').insert({
      'reported_user_id': reportedUserId,
      'reported_by_user_id': currentUserId,
      'reason': reason,
      'description': description,
      'status': 'pending',
    });
    
    // Show success message
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Report submitted. Our team will review it shortly.')),
    );
  } catch (e) {
    // Show error message
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Failed to submit report: $e')),
    );
  }
}
```

**Report Reasons** (show as dropdown or list):
- For Buyers: "Inappropriate behavior", "Harassment", "Spam", "Scam attempt", "Other"
- For Sellers: "Wrong item delivered", "Damaged items", "Fake products", "Poor service", "Other"
- For Riders: "Rude behavior", "Late delivery", "Did not deliver", "Other"

---

### 2. Check Ban Status on Login

**When**: Every time user logs in

**Code**:
```dart
Future<bool> checkIfBanned(int userId) async {
  try {
    // Check user status from users table
    final userData = await supabase
        .from('users')
        .select('id, status')
        .eq('id', userId)
        .single();
    
    if (userData['status'] == 'banned') {
      // Get ban details from ban_account table
      final banData = await supabase
          .from('ban_account')
          .select('ban_id, reason, ban_type, expires_at, admin_notes, created_at')
          .eq('user_id', userId)
          .eq('status', 'active')
          .maybeSingle();
      
      if (banData != null) {
        // Show ban dialog
        showBanDialog(
          reason: banData['reason'],
          banType: banData['ban_type'],
          expiresAt: banData['expires_at'],
        );
        
        return true; // User is banned
      }
    }
    
    return false; // User is not banned
  } catch (e) {
    print('Error checking ban status: $e');
    return false;
  }
}
```

---

### 3. Ban Dialog UI

**Show when**: User is banned and tries to login

**Code**:
```dart
void showBanDialog({
  required String reason,
  required String banType,
  String? expiresAt,
}) {
  String message = 'Your account has been banned.\n\n';
  message += 'Reason: $reason\n\n';
  
  if (banType == 'temporary' && expiresAt != null) {
    final expiryDate = DateTime.parse(expiresAt);
    message += 'This ban will expire on: ${DateFormat('MMM dd, yyyy').format(expiryDate)}';
  } else {
    message += 'This is a permanent ban.';
  }
  
  showDialog(
    context: context,
    barrierDismissible: false,
    builder: (context) => AlertDialog(
      title: Row(
        children: [
          Icon(Icons.block, color: Colors.red, size: 32),
          SizedBox(width: 12),
          Text('Account Banned'),
        ],
      ),
      content: Text(message),
      actions: [
        TextButton(
          onPressed: () {
            Navigator.of(context).pop();
            // Logout and go to login screen
            supabase.auth.signOut();
            Navigator.of(context).pushNamedAndRemoveUntil(
              '/login',
              (route) => false,
            );
          },
          child: Text('OK'),
        ),
      ],
    ),
  );
}
```

---

### 4. Check Ban Status on App Startup

**When**: Every time app starts (in main.dart or splash screen)

**Code**:
```dart
Future<void> checkBanStatusOnStartup() async {
  try {
    final user = supabase.auth.currentUser;
    
    if (user == null) return;
    
    // Get user data
    final userData = await supabase
        .from('users')
        .select('id, status')
        .eq('email', user.email)
        .single();
    
    if (userData['status'] == 'banned') {
      // User was banned while offline
      final isBanned = await checkIfBanned(userData['id']);
      
      if (isBanned) {
        // Logout user
        await supabase.auth.signOut();
        
        // Navigate to login screen
        Navigator.of(context).pushNamedAndRemoveUntil(
          '/login',
          (route) => false,
        );
      }
    }
  } catch (e) {
    print('Error checking ban status on startup: $e');
  }
}
```

---

### 5. Real-time Ban Detection (Optional but Recommended)

**When**: While user is using the app

**Code**:
```dart
void setupBanListener(int userId) {
  supabase
      .channel('user_status_$userId')
      .on(
        RealtimeListenTypes.postgresChanges,
        ChannelFilter(
          event: 'UPDATE',
          schema: 'public',
          table: 'users',
          filter: 'id=eq.$userId',
        ),
        (payload, [ref]) {
          final newStatus = payload['new']['status'];
          
          if (newStatus == 'banned') {
            // User was just banned
            handleUserBanned();
          }
        },
      )
      .subscribe();
}

Future<void> handleUserBanned() async {
  // Logout user
  await supabase.auth.signOut();
  
  // Show ban dialog
  final userId = supabase.auth.currentUser?.id;
  if (userId != null) {
    await checkIfBanned(userId);
  }
  
  // Navigate to login screen
  Navigator.of(context).pushNamedAndRemoveUntil(
    '/login',
    (route) => false,
  );
}
```

---

### 6. Prevent Spam Reports

**Rule**: User cannot report the same person twice within 24 hours

**Code**:
```dart
Future<bool> canReportUser(int reportedUserId) async {
  try {
    final currentUserId = supabase.auth.currentUser?.id;
    
    if (currentUserId == null) return false;
    
    // Check if user already reported this person in the last 24 hours
    final existingReport = await supabase
        .from('reported_accounts')
        .select('report_id')
        .eq('reported_user_id', reportedUserId)
        .eq('reported_by_user_id', currentUserId)
        .gte('created_at', DateTime.now().subtract(Duration(days: 1)).toIso8601String())
        .maybeSingle();
    
    if (existingReport != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('You have already reported this user recently. Please wait before submitting another report.')),
      );
      return false;
    }
    
    return true;
  } catch (e) {
    print('Error checking report eligibility: $e');
    return false;
  }
}
```

---

### 7. Show Report Count (Optional)

**When**: In user profile or admin view

**Code**:
```dart
Future<int> getReportCount(int userId) async {
  try {
    final reports = await supabase
        .from('reported_accounts')
        .select('report_id')
        .eq('reported_user_id', userId)
        .eq('status', 'pending');
    
    return reports.length;
  } catch (e) {
    print('Error getting report count: $e');
    return 0;
  }
}
```

---

## Database Schema Reference

### `reported_accounts` Table
```
- report_id (int, primary key)
- reported_user_id (int, not null) - User being reported
- reported_by_user_id (int, not null) - User who reported
- reason (text, not null)
- description (text, nullable)
- status (varchar) - 'pending', 'reviewed', 'dismissed'
- admin_notes (text, nullable)
- created_at (timestamp)
- updated_at (timestamp)
```

### `ban_account` Table
```
- ban_id (int, primary key)
- user_id (int, not null) - Banned user
- banned_by (int, nullable) - Admin who banned
- reason (text, not null)
- ban_type (varchar) - 'permanent' or 'temporary'
- expires_at (timestamp, nullable) - For temporary bans
- status (varchar) - 'active' or 'lifted'
- admin_notes (text, nullable)
- created_at (timestamp)
- updated_at (timestamp)
```

### `users` Table (relevant field)
```
- status (varchar) - 'approved', 'pending', 'banned', 'suspended'
```

---

## Testing Checklist

- [ ] User can report another user
- [ ] Report is saved in `reported_accounts` table
- [ ] User cannot report same person twice within 24 hours
- [ ] Banned user cannot login (shows ban dialog)
- [ ] Ban dialog shows reason and ban type
- [ ] Temporary ban shows expiration date
- [ ] Real-time ban detection works (user is logged out immediately)
- [ ] App checks ban status on startup

---

## Important Notes

1. **Mobile app only handles reporting** - Admin bans users through web dashboard
2. **Two separate tables** - `reported_accounts` for reports, `ban_account` for bans
3. **Check `users.status` first** - Then query `ban_account` for details
4. **Real-time updates** - Use Supabase Realtime to detect bans instantly
5. **No automatic banning** - Admin must manually review and ban

---

## Summary

**For regular users (mobile app)**:
- Can report other users → Insert into `reported_accounts`
- Cannot ban users (admin only)
- Get banned if admin decides → Check `users.status` and `ban_account`

**For admin (web dashboard)**:
- Reviews reports from `reported_accounts`
- Decides to ban → Insert into `ban_account` + Update `users.status`
- Can unban users → Update `ban_account.status` to 'lifted'

The mobile app only needs to:
1. Submit reports to `reported_accounts`
2. Check ban status from `users` and `ban_account` tables
3. Show ban dialog if user is banned
