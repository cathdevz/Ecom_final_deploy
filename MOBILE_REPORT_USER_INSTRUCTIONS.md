# 📱 Mobile App: Report User Feature Instructions

## 🎯 Overview

Implement a "Report User" feature in the mobile app chat interface, similar to the web version.

---

## 🌐 Web Implementation Reference

### Location in Web:
- **Buyer Chat:** Report button in chat menu (top-right)
- **Seller Chat:** Report button in chat menu
- **Rider Chat:** Report button in chat menu

### How it works:
1. User clicks "Report" button in chat
2. Modal opens with report form
3. User selects violation type and adds description
4. Submits report to `/api/report-user`
5. Admin receives notification

---

## 📋 API Endpoint

### POST `/api/report-user`

**Request:**
```json
{
  "reported_user_id": 123,
  "reason": "Spam: Sending inappropriate messages",
  "severity_level": "medium",
  "description": "User keeps sending spam messages",
  "context": "type:seller",
  "order_id": 456,
  "conversation_id": 789
}
```

**Response (Success):**
```json
{
  "success": true,
  "message": "Thank you for your report. Our team will review it shortly.",
  "report_id": 42
}
```

**Response (Error):**
```json
{
  "success": false,
  "message": "You have already reported this user recently."
}
```

---

## 🎨 UI Design

### Chat Screen - Add Report Button

**Location:** Top-right menu or long-press on chat header

```dart
// Add to AppBar actions
actions: [
  PopupMenuButton(
    itemBuilder: (context) => [
      PopupMenuItem(
        child: Row(
          children: [
            Icon(Icons.flag, color: Colors.red),
            SizedBox(width: 8),
            Text('Report User'),
          ],
        ),
        onTap: () => _showReportDialog(),
      ),
    ],
  ),
]
```

---

## 📝 Report Dialog/Modal

### Design:
```
┌─────────────────────────────┐
│  Report User                │
├─────────────────────────────┤
│                             │
│  Reporting: [User Name]     │
│                             │
│  Violation Type:            │
│  [Dropdown]                 │
│                             │
│  Description:               │
│  [Text Area]                │
│                             │
│  [Cancel]  [Submit Report]  │
└─────────────────────────────┘
```

---

## 🔧 Implementation

### 1. Create Report Service

**File:** `lib/services/report_service.dart`

```dart
import 'package:http/http.dart' as http;
import 'dart:convert';

class ReportService {
  final String baseUrl = 'YOUR_API_URL';
  
  Future<Map<String, dynamic>> reportUser({
    required int reportedUserId,
    required String reason,
    String severityLevel = 'medium',
    String? description,
    String? context,
    int? orderId,
    int? conversationId,
  }) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/api/report-user'),
        headers: {
          'Content-Type': 'application/json',
          'Cookie': 'session_cookie_here', // Include session
        },
        body: jsonEncode({
          'reported_user_id': reportedUserId,
          'reason': reason,
          'severity_level': severityLevel,
          'description': description,
          'context': context,
          'order_id': orderId,
          'conversation_id': conversationId,
        }),
      );
      
      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      } else {
        final error = jsonDecode(response.body);
        throw Exception(error['message'] ?? 'Failed to submit report');
      }
    } catch (e) {
      throw Exception('Error submitting report: $e');
    }
  }
}
```

---

### 2. Create Violation Types

**File:** `lib/models/violation_types.dart`

```dart
class ViolationType {
  final String value;
  final String label;
  final String description;
  
  const ViolationType({
    required this.value,
    required this.label,
    required this.description,
  });
}

// Buyer Violations
const List<ViolationType> buyerViolations = [
  ViolationType(
    value: 'spam',
    label: 'Spam',
    description: 'Sending unwanted or repetitive messages',
  ),
  ViolationType(
    value: 'harassment',
    label: 'Harassment',
    description: 'Threatening or abusive behavior',
  ),
  ViolationType(
    value: 'fake_order',
    label: 'Fake Order',
    description: 'Placing orders with no intention to pay',
  ),
  ViolationType(
    value: 'payment_issue',
    label: 'Payment Issue',
    description: 'Refusing to pay or payment disputes',
  ),
  ViolationType(
    value: 'inappropriate',
    label: 'Inappropriate Content',
    description: 'Sending inappropriate messages or images',
  ),
  ViolationType(
    value: 'other',
    label: 'Other',
    description: 'Other violations',
  ),
];

// Seller Violations
const List<ViolationType> sellerViolations = [
  ViolationType(
    value: 'fake_product',
    label: 'Fake Product',
    description: 'Selling counterfeit or fake items',
  ),
  ViolationType(
    value: 'not_as_described',
    label: 'Not as Described',
    description: 'Product does not match description',
  ),
  ViolationType(
    value: 'poor_quality',
    label: 'Poor Quality',
    description: 'Product quality is unacceptable',
  ),
  ViolationType(
    value: 'no_delivery',
    label: 'No Delivery',
    description: 'Seller did not deliver the product',
  ),
  ViolationType(
    value: 'rude_behavior',
    label: 'Rude Behavior',
    description: 'Unprofessional or rude communication',
  ),
  ViolationType(
    value: 'scam',
    label: 'Scam',
    description: 'Fraudulent or scam activity',
  ),
  ViolationType(
    value: 'other',
    label: 'Other',
    description: 'Other violations',
  ),
];

// Rider Violations
const List<ViolationType> riderViolations = [
  ViolationType(
    value: 'late_delivery',
    label: 'Late Delivery',
    description: 'Rider delivered very late',
  ),
  ViolationType(
    value: 'damaged_product',
    label: 'Damaged Product',
    description: 'Product was damaged during delivery',
  ),
  ViolationType(
    value: 'rude_behavior',
    label: 'Rude Behavior',
    description: 'Unprofessional or rude behavior',
  ),
  ViolationType(
    value: 'no_delivery',
    label: 'No Delivery',
    description: 'Rider did not deliver the product',
  ),
  ViolationType(
    value: 'wrong_address',
    label: 'Wrong Address',
    description: 'Delivered to wrong address',
  ),
  ViolationType(
    value: 'other',
    label: 'Other',
    description: 'Other violations',
  ),
];
```

---

### 3. Create Report Dialog Widget

**File:** `lib/widgets/report_user_dialog.dart`

```dart
import 'package:flutter/material.dart';
import '../models/violation_types.dart';
import '../services/report_service.dart';

class ReportUserDialog extends StatefulWidget {
  final int reportedUserId;
  final String reportedUserName;
  final String userType; // 'buyer', 'seller', or 'rider'
  final int? orderId;
  final int? conversationId;
  
  const ReportUserDialog({
    Key? key,
    required this.reportedUserId,
    required this.reportedUserName,
    required this.userType,
    this.orderId,
    this.conversationId,
  }) : super(key: key);
  
  @override
  State<ReportUserDialog> createState() => _ReportUserDialogState();
}

class _ReportUserDialogState extends State<ReportUserDialog> {
  final _formKey = GlobalKey<FormState>();
  final _descriptionController = TextEditingController();
  final _reportService = ReportService();
  
  ViolationType? _selectedViolation;
  bool _isSubmitting = false;
  
  List<ViolationType> get _violations {
    switch (widget.userType) {
      case 'buyer':
        return buyerViolations;
      case 'seller':
        return sellerViolations;
      case 'rider':
        return riderViolations;
      default:
        return [];
    }
  }
  
  @override
  void dispose() {
    _descriptionController.dispose();
    super.dispose();
  }
  
  Future<void> _submitReport() async {
    if (!_formKey.currentState!.validate()) return;
    if (_selectedViolation == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Please select a violation type')),
      );
      return;
    }
    
    setState(() => _isSubmitting = true);
    
    try {
      final reason = '${_selectedViolation!.label}: ${_descriptionController.text}';
      
      final result = await _reportService.reportUser(
        reportedUserId: widget.reportedUserId,
        reason: reason,
        description: _descriptionController.text,
        context: 'type:${widget.userType}',
        orderId: widget.orderId,
        conversationId: widget.conversationId,
      );
      
      if (result['success'] == true) {
        Navigator.of(context).pop();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(result['message'] ?? 'Report submitted successfully'),
            backgroundColor: Colors.green,
          ),
        );
      } else {
        throw Exception(result['message'] ?? 'Failed to submit report');
      }
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString()),
          backgroundColor: Colors.red,
        ),
      );
    } finally {
      setState(() => _isSubmitting = false);
    }
  }
  
  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text('Report User'),
      content: SingleChildScrollView(
        child: Form(
          key: _formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Reporting: ${widget.reportedUserName}',
                style: TextStyle(
                  fontSize: 14,
                  color: Colors.grey[600],
                ),
              ),
              SizedBox(height: 16),
              
              // Violation Type Dropdown
              DropdownButtonFormField<ViolationType>(
                decoration: InputDecoration(
                  labelText: 'Violation Type',
                  border: OutlineInputBorder(),
                ),
                value: _selectedViolation,
                items: _violations.map((violation) {
                  return DropdownMenuItem(
                    value: violation,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(violation.label),
                        Text(
                          violation.description,
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.grey[600],
                          ),
                        ),
                      ],
                    ),
                  );
                }).toList(),
                onChanged: (value) {
                  setState(() => _selectedViolation = value);
                },
                validator: (value) {
                  if (value == null) {
                    return 'Please select a violation type';
                  }
                  return null;
                },
              ),
              SizedBox(height: 16),
              
              // Description Text Field
              TextFormField(
                controller: _descriptionController,
                decoration: InputDecoration(
                  labelText: 'Description',
                  hintText: 'Please provide details about the issue',
                  border: OutlineInputBorder(),
                ),
                maxLines: 4,
                maxLength: 500,
                validator: (value) {
                  if (value == null || value.trim().isEmpty) {
                    return 'Please provide a description';
                  }
                  if (value.trim().length < 10) {
                    return 'Description must be at least 10 characters';
                  }
                  return null;
                },
              ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: _isSubmitting ? null : () => Navigator.of(context).pop(),
          child: Text('Cancel'),
        ),
        ElevatedButton(
          onPressed: _isSubmitting ? null : _submitReport,
          style: ElevatedButton.styleFrom(
            backgroundColor: Colors.red,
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
              : Text('Submit Report'),
        ),
      ],
    );
  }
}
```

---

### 4. Add to Chat Screen

**File:** `lib/screens/chat/chat_screen.dart`

```dart
// Add to AppBar
AppBar(
  title: Text(chatPartnerName),
  actions: [
    PopupMenuButton(
      icon: Icon(Icons.more_vert),
      itemBuilder: (context) => [
        PopupMenuItem(
          child: Row(
            children: [
              Icon(Icons.flag, color: Colors.red),
              SizedBox(width: 8),
              Text('Report User'),
            ],
          ),
          onTap: () {
            // Delay to allow menu to close
            Future.delayed(Duration(milliseconds: 100), () {
              _showReportDialog();
            });
          },
        ),
      ],
    ),
  ],
)

// Add method to show dialog
void _showReportDialog() {
  showDialog(
    context: context,
    builder: (context) => ReportUserDialog(
      reportedUserId: chatPartnerId,
      reportedUserName: chatPartnerName,
      userType: chatPartnerType, // 'buyer', 'seller', or 'rider'
      orderId: orderId, // if available
      conversationId: conversationId, // if available
    ),
  );
}
```

---

## 🎯 User Flow

### Step 1: User Opens Chat
```
[Chat with Seller Name]
  ⋮ (menu button)
```

### Step 2: User Clicks Menu
```
┌─────────────────┐
│ ⚑ Report User   │
└─────────────────┘
```

### Step 3: Report Dialog Opens
```
┌──────────────────────────┐
│ Report User              │
├──────────────────────────┤
│ Reporting: John Doe      │
│                          │
│ Violation Type:          │
│ [Select violation ▼]     │
│                          │
│ Description:             │
│ [Text area...]           │
│                          │
│ [Cancel] [Submit Report] │
└──────────────────────────┘
```

### Step 4: User Fills Form
```
Violation Type: Spam
Description: "User keeps sending 
promotional messages"
```

### Step 5: Submit
```
✓ Report submitted successfully
```

---

## 🔒 Security & Validation

### Client-Side:
- ✅ Require violation type selection
- ✅ Require description (min 10 characters)
- ✅ Max description length (500 characters)
- ✅ Prevent empty submissions

### Server-Side:
- ✅ Check user is logged in
- ✅ Validate reported_user_id exists
- ✅ Prevent self-reporting
- ✅ Rate limiting (1 report per user per day)
- ✅ Validate severity level
- ✅ Sanitize input

---

## 📊 Database Table

### reported_accounts
```sql
CREATE TABLE reported_accounts (
    report_id INT PRIMARY KEY AUTO_INCREMENT,
    reported_user_id INT NOT NULL,
    reported_by_user_id INT,
    reason VARCHAR(255) NOT NULL,
    description TEXT,
    severity_level ENUM('low', 'medium', 'high', 'critical'),
    status ENUM('pending', 'reviewed', 'resolved', 'dismissed'),
    admin_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (reported_user_id) REFERENCES users(id),
    FOREIGN KEY (reported_by_user_id) REFERENCES users(id)
);
```

---

## 🧪 Testing Checklist

- [ ] Report button appears in chat menu
- [ ] Dialog opens with correct user info
- [ ] Violation types load correctly based on user type
- [ ] Form validation works
- [ ] Submit button shows loading state
- [ ] Success message appears after submission
- [ ] Error messages display correctly
- [ ] Cannot report same user twice in 24 hours
- [ ] Cannot report yourself
- [ ] Admin receives notification (check web admin panel)

---

## 🎯 Quick Prompt for AI Assistant

```
Implement "Report User" feature in Flutter mobile app chat screen:

1. Add report button to chat AppBar menu
2. Create ReportUserDialog widget with:
   - Violation type dropdown (buyer/seller/rider specific)
   - Description text field (required, min 10 chars)
   - Submit button with loading state
3. Create ReportService to call POST /api/report-user
4. Show success/error messages

API Endpoint: POST /api/report-user
Request: {reported_user_id, reason, description, context}
Response: {success, message, report_id}

Violation types:
- Buyer: spam, harassment, fake_order, payment_issue
- Seller: fake_product, not_as_described, poor_quality, scam
- Rider: late_delivery, damaged_product, rude_behavior

See MOBILE_REPORT_USER_INSTRUCTIONS.md for complete implementation.
```

---

**Last Updated:** April 14, 2026
**Web Implementation:** ✅ Complete
**Mobile Implementation:** ⏳ Pending
