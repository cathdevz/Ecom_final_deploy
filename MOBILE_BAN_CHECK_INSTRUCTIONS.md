# Mobile App: Ban Check Implementation

## Database Connection

**Mobile app connects to the SAME Supabase database as the web app.** All tables (`ban_account`, `reported_accounts`, `users`, etc.) are shared between web and mobile.

**Supabase Connection**:
- URL: `https://lcifhdhhbdkuhqlnfkek.supabase.co`
- Same tables, same data, real-time sync

---

## Implementation Guide

### 1. Check Ban Status on Login (Direct Supabase Query)

```dart
import 'package:supabase_flutter/supabase_flutter.dart';

final supabase = Supabase.instance.client;

Future<LoginResult> login(String email, String password) async {
  try {
    // Login with Supabase Auth
    final authResponse = await supabase.auth.signInWithPassword(
      email: email,
      password: password,
    );
    
    if (authResponse.user != null) {
      // Query user status from users table
      final userData = await supabase
          .from('users')
          .select('id, email, role, status, full_name, store_name')
          .eq('email', email)
          .single();
      
      // Check if user is banned
      if (userData['status'] == 'banned') {
        // Check ban details from ban_account table
        final banData = await supabase
            .from('ban_account')
            .select('reason, ban_type, expires_at')
            .eq('user_id', userData['id'])
            .eq('status', 'active')
            .maybeSingle();
        
        String banMessage = 'Your account has been banned.';
        if (banData != null) {
          banMessage += '\nReason: ${banData['reason']}';
          if (banData['ban_type'] == 'temporary' && banData['expires_at'] != null) {
            banMessage += '\nExpires: ${banData['expires_at']}';
          }
        }
        
        // Sign out
        await supabase.auth.signOut();
        
        return LoginResult(
          success: false,
          message: banMessage,
          isBanned: true,
        );
      }
      
      // Save user data locally
      await saveUserData(userData);
      
      return LoginResult(
        success: true,
        user: User.fromJson(userData),
      );
    }
    
    return LoginResult(
      success: false,
      message: 'Invalid credentials',
    );
  } catch (e) {
    return LoginResult(
      success: false,
      message: 'Login failed: $e',
    );
  }
}
```

---

### 2. Check Ban Status on App Startup (Direct Supabase Query)

```dart
Future<void> checkUserStatus(BuildContext context) async {
  try {
    final user = supabase.auth.currentUser;
    
    if (user == null) return;
    
    // Query user status directly from Supabase
    final userData = await supabase
        .from('users')
        .select('id, status')
        .eq('email', user.email)
        .single();
    
    // Check if user is banned
    if (userData['status'] == 'banned') {
      // Get ban details
      final banData = await supabase
          .from('ban_account')
          .select('reason, ban_type, expires_at')
          .eq('user_id', userData['id'])
          .eq('status', 'active')
          .maybeSingle();
      
      // Log out user
      await supabase.auth.signOut();
      await clearLocalData();
      
      // Show banned message
      if (context.mounted) {
        showDialog(
          context: context,
          barrierDismissible: false,
          builder: (context) => AlertDialog(
            title: Text('Account Banned'),
            content: Text(
              banData != null 
                ? 'Your account has been banned.\nReason: ${banData['reason']}'
                : 'Your account has been banned. Please contact support.'
            ),
            actions: [
              TextButton(
                onPressed: () {
                  Navigator.of(context).pop();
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
    }
  } catch (e) {
    print('Error checking user status: $e');
  }
}
```

---

### 3. Real-time Ban Detection (Supabase Realtime)

```dart
// Listen for changes to user status in real-time
void setupBanListener(int userId, BuildContext context) {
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
            handleUserBanned(context);
          }
        },
      )
      .subscribe();
}

Future<void> handleUserBanned(BuildContext context) async {
  await supabase.auth.signOut();
  await clearLocalData();
  
  if (context.mounted) {
    showBannedDialog(context);
  }
}
```

---

### 4. Check Ban Status Before Critical Actions (Direct Supabase Query)

```dart
Future<bool> isUserBanned() async {
  try {
    final user = supabase.auth.currentUser;
    if (user == null) return false;
    
    final userData = await supabase
        .from('users')
        .select('status')
        .eq('email', user.email)
        .single();
    
    return userData['status'] == 'banned';
  } catch (e) {
    print('Error checking ban status: $e');
    return false;
  }
}

// Use before placing order, sending message, etc.
Future<void> placeOrder(BuildContext context) async {
  if (await isUserBanned()) {
    if (context.mounted) {
      showBannedDialog(context);
    }
    return;
  }
  
  // Proceed with order...
}
```

---

### 5. Initialize Supabase in Mobile App

```dart
// main.dart
import 'package:supabase_flutter/supabase_flutter.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  
  await Supabase.initialize(
    url: 'https://lcifhdhhbdkuhqlnfkek.supabase.co',
    anonKey: 'YOUR_SUPABASE_ANON_KEY', // Get from Supabase dashboard
  );
  
  runApp(MyApp());
}
```

### 6. Query Ban Details

```dart
Future<BanInfo?> getBanDetails(int userId) async {
  try {
    final banData = await supabase
        .from('ban_account')
        .select('ban_id, reason, ban_type, expires_at, admin_notes, created_at')
        .eq('user_id', userId)
        .eq('status', 'active')
        .maybeSingle();
    
    if (banData == null) return null;
    
    return BanInfo(
      banId: banData['ban_id'],
      reason: banData['reason'],
      banType: banData['ban_type'],
      expiresAt: banData['expires_at'] != null 
          ? DateTime.parse(banData['expires_at']) 
          : null,
      adminNotes: banData['admin_notes'],
      createdAt: DateTime.parse(banData['created_at']),
    );
  } catch (e) {
    print('Error getting ban details: $e');
    return null;
  }
}

class BanInfo {
  final int banId;
  final String reason;
  final String banType;
  final DateTime? expiresAt;
  final String? adminNotes;
  final DateTime createdAt;
  
  BanInfo({
    required this.banId,
    required this.reason,
    required this.banType,
    this.expiresAt,
    this.adminNotes,
    required this.createdAt,
  });
}
```

---

## User Status Values

```dart
class UserStatus {
  static const String approved = 'approved';
  static const String pending = 'pending';
  static const String banned = 'banned';
  static const String suspended = 'suspended';
}
```

---

## Ban Dialog Widget

```dart
void showBannedDialog(BuildContext context) {
  showDialog(
    context: context,
    barrierDismissible: false,
    builder: (context) => AlertDialog(
      title: Row(
        children: [
          Icon(Icons.block, color: Colors.red),
          SizedBox(width: 8),
          Text('Account Banned'),
        ],
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Your account has been banned due to violation of our terms of service.',
            style: TextStyle(fontSize: 16),
          ),
          SizedBox(height: 16),
          Text(
            'If you believe this is a mistake, please contact our support team.',
            style: TextStyle(fontSize: 14, color: Colors.grey[600]),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () {
            Navigator.of(context).pop();
            // Navigate to login screen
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

## Summary

✅ **Same Supabase database** - web and mobile share the same tables

✅ **Direct queries** - mobile app queries `users` and `ban_account` tables directly

✅ **Real-time sync** - use Supabase Realtime to detect bans instantly

✅ **Check on login** - prevent banned users from logging in

✅ **Check on app startup** - detect if user was banned while offline

✅ **Check before critical actions** - prevent banned users from placing orders, etc.

✅ **Show ban details** - display reason, type, and expiration from `ban_account` table

**Key advantage**: Since mobile connects to same Supabase database, any ban applied by admin on web is instantly reflected in mobile app.
