#!/usr/bin/env python3
"""
Create test data for Reported Accounts feature
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from super_admin import get_db_connection

def create_test_data():
    """Create sample reported accounts for testing"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        print("Checking if test data already exists...")
        
        # Check reported accounts count
        cursor.execute("SELECT COUNT(*) FROM reported_accounts")
        result = cursor.fetchone()
        existing_count = result[0] if result else 0
        
        if existing_count > 0:
            print(f"✓ Already have {existing_count} reported accounts")
            return
        
        print("Creating test reported accounts...")
        
        # Get some users to use
        cursor.execute("SELECT id FROM users LIMIT 3")
        users = cursor.fetchall()
        
        if not users or len(users) < 2:
            print("✗ Not enough users in database to create test data")
            print("  Need at least 2 users (one to be reported, one to report)")
            conn.close()
            return
        
        # Get user IDs
        reported_user_id = users[0][0]
        reporter_user_id = users[1][0] if len(users) > 1 else users[0][0]
        
        # Insert test reported accounts
        test_reports = [
            {
                'reported_user_id': reported_user_id,
                'reported_by_user_id': reporter_user_id,
                'reason': 'Inappropriate behavior',
                'description': 'User was rude and abusive in chat'
            },
            {
                'reported_user_id': reported_user_id,
                'reported_by_user_id': reporter_user_id,
                'reason': 'Suspicious transaction',
                'description': 'Multiple failed payment attempts'
            }
        ]
        
        for report in test_reports:
            cursor.execute("""
                INSERT INTO reported_accounts 
                (reported_user_id, reported_by_user_id, reason, description, status, created_at)
                VALUES (%s, %s, %s, %s, 'pending', NOW())
            """, (
                report['reported_user_id'],
                report['reported_by_user_id'],
                report['reason'],
                report['description']
            ))
        
        conn.commit()
        print(f"✓ Created {len(test_reports)} test reported accounts")
        print(f"  Reported user ID: {reported_user_id}")
        print(f"  Reporter user ID: {reporter_user_id}")
        
        conn.close()
        
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=" * 70)
    print("REPORTED ACCOUNTS TEST DATA GENERATOR")
    print("=" * 70)
    print()
    create_test_data()
    print()
    print("=" * 70)
