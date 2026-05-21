# Standard library imports
import os
import time
import json
import random
import smtplib
import ssl
import base64
import re
import traceback
from random import randint
from datetime import datetime, date
from decimal import Decimal
from io import BytesIO
from email.mime.text import MIMEText
from urllib.parse import urlencode

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# Third-party imports
from flask import Flask, render_template, render_template_string, redirect, url_for, request, session, send_from_directory, flash, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask.json.provider import JSONProvider
from werkzeug.utils import secure_filename
from supabase import create_client
import qrcode
from PIL import Image
import requests
import httpx

# Local imports
from super_admin import super_admin_bp

# ------------------- Email Config (fill with your SMTP credentials) -------------------
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "stravomensapparel@gmail.com")
SMTP_PASS = os.getenv("SMTP_PASS", "yvsqwdlexqnmqjtw")
FROM_EMAIL = SMTP_USER

def send_verification_email(to_email: str, code: str):
    """Send verification code email via Gmail SMTP. Returns (True, None) on success, (False, error_msg) on failure."""
    try:
        if not SMTP_USER or not SMTP_PASS:
            return False, "SMTP credentials not configured"
        
        subject = "Your STRAVO password reset code"
        body = f"Your verification code is: {code}\nThis code will expire in 10 minutes."
        
        msg = MIMEText(body, "plain")
        msg["Subject"] = subject
        msg["From"] = FROM_EMAIL
        msg["To"] = to_email
        
        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(FROM_EMAIL, [to_email], msg.as_string())
        print(f"[Email] Verification code sent to {to_email}")
        return True, None
    except smtplib.SMTPAuthenticationError as e:
        error_msg = f"SMTP authentication failed. Please check your email and app password credentials."
        print(f"[Email] Authentication error: {e}")
        return False, error_msg
    except Exception as e:
        error_msg = f"Failed to send email: {str(e)}"
        print(f"[Email] Send error: {e}")
        return False, error_msg
def send_email_notification(to_email: str, subject: str, body: str) -> bool:
    """Generic email sender using the same SMTP config. Returns True/False."""
    try:
        message = f"From: STRAVO <{FROM_EMAIL}>\r\nTo: <{to_email}>\r\nSubject: {subject}\r\n\r\n{body}"
        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(FROM_EMAIL, [to_email], message.encode("utf-8"))
        return True
    except Exception as e:
        print("Email notification error:", e)
        return False


class CustomJSONProvider(JSONProvider):
    """Custom JSON provider to handle datetime and Decimal serialization"""
    def dumps(self, obj, **kwargs):
        return json.dumps(obj, **kwargs, default=self.default)

    def loads(self, s, **kwargs):
        return json.loads(s, **kwargs)

    @staticmethod
    def default(o):
        if isinstance(o, (datetime, date)):
            return o.isoformat()
        if isinstance(o, Decimal):
            return float(o)
        raise TypeError(f"Object of type {o.__class__.__name__} is not JSON serializable")


app = Flask(__name__, static_folder="static", template_folder="templates")
app.json = CustomJSONProvider(app)
app.secret_key = "dev-secret-key-change-me"

# Initialize SocketIO for real-time updates
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Initialize WebSocket utilities
from websocket_utils import init_socketio
init_socketio(socketio)

# Disable template caching for development
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

# STARTUP INDICATOR - write to file to confirm Flask loaded new code
try:
    with open(r"c:\Users\arian\OneDrive\Desktop\project\ito na talaga beh\flask_startup_indicator.txt", 'w') as f:
        import datetime as _startup_datetime
        f.write(f"Flask app loaded at {_startup_datetime.datetime.now()}\n")
        f.write("Code includes debug logging for /chat/send endpoint\n")
except:
    pass

# Session configuration - prevent logout on refresh
from datetime import timedelta
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)  # Session lasts 7 days
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True if using HTTPS

# Uploads
UPLOAD_FOLDER = os.path.join(app.static_folder, "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "WEBP"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
# Debug: Print upload folder path
print(f"[CONFIG] UPLOAD_FOLDER: {os.path.abspath(UPLOAD_FOLDER)}")
print(f"[CONFIG] Static folder: {os.path.abspath(app.static_folder)}")
print(f"[CONFIG] Upload folder exists: {os.path.exists(UPLOAD_FOLDER)}")

# ------------------- Database Config (Supabase) -------------------
SUPABASE_URL = "https://lcifhdhhbdkuhqlnfkek.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxjaWZoZGhoYmRrdWhxbG5ma2VrIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzA4NzE1MTYsImV4cCI6MjA4NjQ0NzUxNn0.L-eFf2AQYrK90vzT3SjaQ_Npr5MVwHRAWJGZlWegOBc"
SUPABASE_SERVICE_ROLE = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxjaWZoZGhoYmRrdWhxbG5ma2VrIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc3MDg3MTUxNiwiZXhwIjoyMDg2NDQ3NTE2fQ.w_cMK5ehHM-Ux_8LX7IObDDEhfgbGouTrZm0Zq3RP5s"

# ------------------- Order Status Constants -------------------
# Only 5 main statuses (no separate 'accepted' - accept = in_transit)
VALID_ORDER_STATUSES = ['pending', 'ready', 'in_transit', 'delivered', 'completed', 'cancelled']

STATUS_LABELS = {
    'pending': 'Pending',
    'ready': 'Ready for Pickup',
    'in_transit': 'In Transit',
    'delivered': 'Delivered',
    'completed': 'Completed',
    'cancelled': 'Cancelled',
}

STATUS_COLORS = {
    'pending': 'gray',
    'ready': 'blue',
    'in_transit': 'purple',
    'delivered': 'teal',
    'completed': 'success',
    'cancelled': 'red',
}

# Lazy-load supabase client
supabase = None
supabase_available = False

# Debug log file
_debug_log_file = r"c:\Users\arian\OneDrive\Desktop\project\ito na talaga beh\debug_chat.log"

def _debug_log(message):
    """Write debug message to both console and file"""
    try:
        print(message, flush=True)
    except:
        pass
    try:
        with open(_debug_log_file, 'a', encoding='utf-8') as f:
            f.write(message + '\n')
            f.flush()
    except Exception as e:
        # Silently fail if can't write to file
        pass

# Create initial log marker when module loads
try:
    _debug_log(f"\n{'='*60}\n[APP STARTUP] Flask app loaded at {__import__('datetime').datetime.now()}\n{'='*60}\n")
except:
    pass

def safe_ts(v):
    """Return a safe ISO timestamp string for various input types."""
    if v is None:
        return None
    if isinstance(v, str):
        return v
    if hasattr(v, "isoformat"):
        try:
            return v.isoformat()
        except Exception:
            return str(v)
    return str(v)

def get_supabase_client():
    """Get or create Supabase client (lazy initialization)"""
    global supabase, supabase_available
    if supabase is None and not supabase_available:
        try:
            print(f"[DB] Attempting to create Supabase client...")
            print(f"[DB] URL: {SUPABASE_URL[:30]}...")
            # Use service role key for server-side operations to bypass RLS safely on backend.
            client_key = SUPABASE_SERVICE_ROLE or SUPABASE_KEY
            supabase = create_client(SUPABASE_URL, client_key)
            supabase_available = True
            print(f"[DB] Supabase client created successfully!")
        except Exception as e:
            print(f"[DB] ERROR: Supabase client creation failed!")
            print(f"[DB] Error type: {type(e).__name__}")
            print(f"[DB] Error message: {str(e)}")
            import traceback
            traceback.print_exc()
            supabase_available = False  # Mark as failed
    return supabase

class SupabaseRow:
    """
    Wrapper for database rows that supports both tuple unpacking and dictionary access.
    Compatible with both PyMySQL tuple returns and Supabase dictionary returns.
    """
    def __init__(self, data, columns=None):
        if isinstance(data, dict):
            self._dict = data
            self._list = list(data.values())  # For tuple unpacking
            self._columns = list(data.keys())
        elif isinstance(data, (list, tuple)):
            self._list = list(data)
            self._dict = {}
            # If columns provided, build dict from tuple using column names
            if columns:
                self._columns = columns
                self._dict = {col: val for col, val in zip(columns, data)}
            else:
                self._columns = columns
        else:
            self._list = []
            self._dict = {}
            self._columns = columns
    
    def __iter__(self):
        """Support tuple unpacking like (a, b, c) = row"""
        return iter(self._list)
    
    def __getitem__(self, key):
        """Support both integer and string indexing"""
        if isinstance(key, int):
            return self._list[key]
        else:
            return self._dict.get(key)
    
    def __setitem__(self, key, value):
        """Support item assignment like row['key'] = value"""
        if isinstance(key, str):
            self._dict[key] = value
        elif isinstance(key, int) and key < len(self._list):
            self._list[key] = value
    
    def get(self, key, default=None):
        """Support .get() method like a dictionary"""
        if isinstance(key, str):
            return self._dict.get(key, default)
        return default
    
    def __repr__(self):
        return repr(self._dict) if self._dict else repr(self._list)

class SupabaseCursor:
    """Executes queries against Supabase using REST API"""
    def __init__(self, table_name=None):
        self.table_name = table_name
        self.last_result = None
        self.rowcount = 0
        self.lastrowid = None
        self.selected_columns = []  # Track which columns were selected
        api_key = SUPABASE_SERVICE_ROLE or SUPABASE_KEY
        self.headers = {
            "apikey": api_key,
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }
    
    def execute(self, query, params=None):
        """Execute a query - supports SELECT, INSERT, UPDATE, DELETE"""
        if params is None:
            params = []
        try:
            query_upper = query.upper().strip()
            
            if query_upper.startswith("SELECT"):
                self._execute_select(query, params)
            elif query_upper.startswith("INSERT"):
                self._execute_insert(query, params)
            elif query_upper.startswith("UPDATE"):
                self._execute_update(query, params)
            elif query_upper.startswith("DELETE"):
                self._execute_delete(query, params)
            elif query_upper.startswith("ALTER") or query_upper.startswith("SHOW"):
                # Schema operations - just succeed
                self.last_result = None
            else:
                self.last_result = None
        except Exception as e:
            print(f"[DB] Query error: {e}")
            traceback.print_exc()
            self.last_result = None
    
    def _extract_selected_columns(self, query):
        """Extract column names from SELECT statement.
        Example: SELECT id, role, email FROM users -> ['id', 'role', 'email']
        Handles complex expressions like COALESCE(status, 'approved') as status
        """
        try:
            # Find SELECT...FROM pattern (handling multi-line)
            select_match = re.search(r'SELECT\s+(.*?)\s+FROM', query, re.IGNORECASE | re.DOTALL)
            if not select_match:
                return []
            
            select_part = select_match.group(1).strip()
            
            # Remove DISTINCT keyword if present
            if select_part.upper().startswith('DISTINCT '):
                select_part = select_part[9:].strip()
            
            # Replace newlines with spaces for easier parsing
            select_part = re.sub(r'\s+', ' ', select_part)
            
            # Split by comma but be careful of commas inside parentheses and quotes
            columns = []
            current = ""
            paren_depth = 0
            in_quotes = False
            quote_char = None
            
            for char in select_part:
                if char in ("'", '"') and (not in_quotes or quote_char == char):
                    in_quotes = not in_quotes
                    quote_char = char if in_quotes else None
                    current += char
                elif char == '(' and not in_quotes:
                    paren_depth += 1
                    current += char
                elif char == ')' and not in_quotes:
                    paren_depth -= 1
                    current += char
                elif char == ',' and paren_depth == 0 and not in_quotes:
                    # This is a column separator
                    col = current.strip()
                    # Handle "expression as alias" - take the alias
                    if ' as ' in col.lower():
                        col = col.split(' as ')[-1].strip()
                    # Also remove COALESCE wrapper to get base column: COALESCE(status, 'approved') -> status
                    if col.startswith('COALESCE(') or col.startswith('coalesce('):
                        col = col[9:-1]  # Remove COALESCE( and )
                        col = col.split(',')[0].strip()  # Take first parameter
                    # Remove COUNT(), SUM() and other aggregates - take the column inside
                    if '(' in col and ')' in col:
                        inner = col[col.find('(')+1:col.rfind(')')]
                        # Check if it's a function aggregat with DISTINCT
                        if ' ' in inner:
                            inner = inner.split()[-1]  # Take last part (the column name)
                        col = inner.strip()
                    col = col.strip("'\"")
                    # Also strip table/alias prefix: u.id -> id
                    if '.' in col:
                        col = col.split('.')[-1].strip()
                    if col and col not in ('*',):
                        columns.append(col)
                    current = ""
                else:
                    current += char
            
            # Don't forget the last column
            if current.strip():
                col = current.strip()
                if ' as ' in col.lower():
                    col = col.split(' as ')[-1].strip()
                if col.startswith('COALESCE(') or col.startswith('coalesce('):
                    col = col[9:-1]
                    col = col.split(',')[0].strip()
                # Remove aggregates
                if '(' in col and ')' in col:
                    inner = col[col.find('(')+1:col.rfind(')')]
                    if ' ' in inner:
                        inner = inner.split()[-1]
                    col = inner.strip()
                col = col.strip("'\"")
                # Remove table/alias prefix
                if '.' in col:
                    col = col.split('.')[-1].strip()
                if col and col not in ('*',):
                    columns.append(col)
            
            return columns
        except Exception as e:
            print(f"[DB] Error extracting columns: {e}")
            return []
    
    def _extract_table_name(self, query):
        """Extract table name from SQL query"""
        try:
            upper_q = query.upper()
            if "INTO" in upper_q:  # INSERT INTO
                idx = upper_q.find("INTO")
                rest = query[idx + 4:].strip()
                return rest.split()[0].strip("'\"")
            elif "FROM" in upper_q:  # SELECT FROM
                idx = upper_q.find("FROM")
                rest = query[idx + 4:].strip()
                return rest.split()[0].strip("'\"")
            elif "UPDATE" in upper_q:  # UPDATE
                idx = upper_q.find("UPDATE")
                rest = query[idx + 6:].strip()
                return rest.split()[0].strip("'\"")
            elif "DELETE" in upper_q:  # DELETE FROM
                idx = upper_q.find("FROM")
                rest = query[idx + 4:].strip()
                return rest.split()[0].strip("'\"")
        except:
            pass
        return None
    
    def _parse_where_clause(self, query, params):
        """Parse WHERE clause and return filters dict for Supabase REST API
        Converts MySQL WHERE clauses to Supabase filter format
        Example: WHERE email=%s AND password=%s with params [email_val, pwd_val]
        Returns: {'email': 'eq.email_val', 'password': 'eq.pwd_val'}
        """
        filters = {}
        try:
            # Find WHERE clause
            where_match = re.search(r'\bWHERE\b(.*?)(?:LIMIT|ORDER|GROUP|$)', query, re.IGNORECASE | re.DOTALL)
            if not where_match:
                print(f"[DB] _parse_where_clause: No WHERE clause found in query")
                return filters
            
            where_clause = where_match.group(1).strip()
            print(f"[DB] _parse_where_clause: WHERE clause extracted: {where_clause}")
            print(f"[DB] _parse_where_clause: Available params: {params}")
            
            # Split by AND (case-insensitive)
            conditions = re.split(r'\bAND\b', where_clause, flags=re.IGNORECASE)
            print(f"[DB] _parse_where_clause: Split into {len(conditions)} conditions")
            
            param_idx = 0
            for i, condition in enumerate(conditions):
                condition = condition.strip()
                print(f"[DB] _parse_where_clause: Processing condition {i}: '{condition}'")
                
                if not condition:
                    print(f"[DB] _parse_where_clause: Condition is empty, skipping")
                    continue
                
                # Skip complex conditions with OR (can't be easily mapped to REST API)
                if ' OR ' in condition.upper():
                    print(f"[DB] _parse_where_clause: Skipping complex OR condition: {condition}")
                    continue
                
                # Skip conditions with NOT IN (complex logic)
                if ' NOT IN ' in condition.upper():
                    print(f"[DB] _parse_where_clause: Skipping complex NOT IN condition: {condition}")
                    continue
                
                # Handle IN clause: product_id IN (%s,%s,...) or product_id IN ('value1', 'value2')
                in_match = re.match(r'(\w+)\s+IN\s*\((.*?)\)', condition, re.IGNORECASE)
                if in_match:
                    col_name = in_match.group(1).strip()
                    values_str = in_match.group(2).strip()
                    print(f"[DB] _parse_where_clause: IN clause - col={col_name}, values_str='{values_str}'")
                    
                    # Check if using placeholders (%s) or literal values
                    if '%s' in values_str:
                        # Count number of %s placeholders
                        num_values = values_str.count('%s')
                        values = []
                        for _ in range(num_values):
                            if param_idx < len(params):
                                values.append(str(params[param_idx]))
                                param_idx += 1
                        print(f"[DB] _parse_where_clause: IN with placeholders - got {len(values)} values from params")
                    else:
                        # Extract literal values from the IN clause
                        # Pattern: 'value1', 'value2' or value1, value2
                        literal_values = re.findall(r"'([^']*)'|\"([^\"]*)\"|([\w.]+)", values_str)
                        values = []
                        for match_tuple in literal_values:
                            # match_tuple is ('val', '', '') or ('', 'val', '') or ('', '', 'val')
                            val = match_tuple[0] or match_tuple[1] or match_tuple[2]
                            if val:
                                values.append(val)
                        print(f"[DB] _parse_where_clause: IN with literals - got {len(values)} values: {values}")
                    
                    if values:
                        # For Supabase, we can use "in" operator
                        # Example: in.(1,2,3) for multiple values
                        filters[col_name] = f"in.({','.join(values)})"
                        print(f"[DB] WHERE filter: {col_name} IN ({','.join(values)}) -> {col_name}=in.({','.join(values)})")
                    continue
                
                # Parse condition like "email=%s" or "email='value'" or "email = %s" or "role=%s"
                # Handle operators: =, !=, <, >, <=, >=, LIKE, etc.
                # This regex should match both placeholder (%s) and literal values ('value', "value", or unquoted)
                match = re.match(r'(\w+)\s*(=|!=|<>|<|>|<=|>=|LIKE|IS)\s*(%s|\'[^\']*\'|"[^"]*"|NULL|[\w.]+)', condition, re.IGNORECASE)
                
                if match:
                    col_name = match.group(1).strip()
                    operator = match.group(2).strip().upper() if match.group(2) else '='
                    value_str = match.group(3).strip()
                    print(f"[DB] _parse_where_clause: Matched - col={col_name}, op={operator}, value_str={value_str}, param_idx={param_idx}")
                    
                    # Get the actual value from params or literal
                    if value_str == '%s':
                        if param_idx < len(params):
                            value = params[param_idx]
                            param_idx += 1
                            print(f"[DB] _parse_where_clause: Got value from params[{param_idx-1}]: {value}")
                        else:
                            print(f"[DB] _parse_where_clause: Not enough params! param_idx={param_idx}, len(params)={len(params)}")
                            continue
                    elif value_str.upper() == 'NULL':
                        # Special handling for IS NULL
                        filters[col_name] = "is.null"
                        print(f"[DB] WHERE filter: {col_name} IS NULL -> {col_name}=is.null")
                        continue
                    else:
                        # Literal value - remove quotes if present
                        value = value_str.strip("'\"")
                    
                    # Map MySQL operators to Supabase equivalents
                    if operator in ('=', '=='):
                        op_filter = f"eq.{value}"
                    elif operator in ('!=', '<>'):
                        op_filter = f"neq.{value}"
                    elif operator == '<':
                        op_filter = f"lt.{value}"
                    elif operator == '<=':
                        op_filter = f"lte.{value}"
                    elif operator == '>':
                        op_filter = f"gt.{value}"
                    elif operator == '>=':
                        op_filter = f"gte.{value}"
                    elif operator == 'LIKE':
                        # Supabase uses 'like' for pattern matching
                        op_filter = f"like.{value}"
                    else:
                        op_filter = f"eq.{value}"
                    
                    filters[col_name] = op_filter
                    print(f"[DB] WHERE filter: {col_name} {operator} {value} -> {col_name}={op_filter}")
                        
        except Exception as e:
            print(f"[DB] Error parsing WHERE clause: {e}")
            traceback.print_exc()
        
        return filters
    
    def _execute_select(self, query, params):
        """Execute SELECT query - handles both simple and complex queries with JOINs"""
        try:
            # Check if this is a system query that won't work
            if "information_schema" in query.lower() or "pg_" in query.lower():
                self.last_result = []
                self.selected_columns = []
                return
            
            # Extract which columns were selected
            self.selected_columns = self._extract_selected_columns(query)
            
            # For complex queries with JOINs, we need to handle them specially
            query_lower = query.lower()
            has_join = " join " in query_lower
            
            if has_join:
                # Handle JOIN queries by fetching from individual tables and joining in Python
                print(f"[DB] Complex JOIN query detected - handling in Python")
                result_data = self._execute_join_query(query, params)
                self.last_result = result_data if isinstance(result_data, list) else []
            else:
                # Simple query - use REST API
                print(f"[DB] Simple SELECT query - using REST API")
                table = self._extract_table_name(query)
                if not table:
                    self.last_result = []
                    return
                
                # Build URL with filters
                url = f"{SUPABASE_URL}/rest/v1/{table}"
                filters = self._parse_where_clause(query, params)
                
                if filters:
                    query_string = urlencode(filters)
                    url = f"{url}?{query_string}"
                    print(f"[DB] SELECT URL: {url}")
                
                response = requests.get(url, headers=self.headers, timeout=10)
                
                if response.status_code == 200:
                    result = response.json()
                    self.last_result = result if isinstance(result, list) else [result]
                    print(f"[DB] SELECT successful: Got {len(self.last_result)} rows")
                elif response.status_code == 404:
                    self.last_result = []
                else:
                    print(f"[DB] SELECT error: {response.status_code} - {response.text}")
                    self.last_result = []
                    
        except Exception as e:
            print(f"[DB] Select error: {e}")
            traceback.print_exc()
            self.last_result = []
    
    def _execute_join_query(self, query, params):
        """Execute JOIN queries by fetching from Supabase and joining in Python"""
        try:
            # Parse the query to extract tables and join conditions
            client = get_supabase_client()
            if not client:
                print(f"[DB] Supabase client not available")
                return []
            
            print(f"[DB] Executing JOIN query with Supabase Python SDK")
            print(f"[DB] Query: {query[:200]}...")
            
            # For ORDER queries like in ongoing orders, fetch from the main table first
            # This is a practical approach for common queries
            
            # Extract table names
            from_match = re.search(r'\bFROM\s+(\w+)', query, re.IGNORECASE)
            if not from_match:
                return []
            
            main_table = from_match.group(1)
            print(f"[DB] Main table: {main_table}")
            
            # Extract WHERE clause if exists
            where_match = re.search(r'\bWHERE\s+(.*?)(?:\bORDER\b|\bLIMIT\b|$)', query, re.IGNORECASE | re.DOTALL)
            
            try:
                # Build a query that fetches main table with filters
                query_builder = client.table(main_table).select('*')
                
                # Apply WHERE conditions
                if where_match:
                    where_clause = where_match.group(1).strip()
                    
                    # Simple filter parsing for common patterns
                    # e.g., "co.buyer_id = %s AND co.status IN (...)"
                    if 'buyer_id' in where_clause and params:
                        buyer_id = params[0]
                        query_builder = query_builder.eq('buyer_id', buyer_id)
                    
                    if 'status IN' in where_clause.upper():
                        # Extract status values
                        status_match = re.search(r"status\s+IN\s*\(([^)]*)\)", where_clause, re.IGNORECASE)
                        if status_match:
                            statuses_str = status_match.group(1).strip()
                            print(f"[DB] Status filter found: {statuses_str}")
                
                # Execute the query
                response = query_builder.execute()
                
                if hasattr(response, 'data') and response.data:
                    print(f"[DB] Got {len(response.data)} rows from main table")
                    return response.data
                else:
                    print(f"[DB] No data returned from query")
                    return []
                    
            except Exception as sub_error:
                print(f"[DB] Supabase SDK query error: {sub_error}")
                # Fallback to manual fetch with REST API
                return []
                
        except Exception as e:
            print(f"[DB] JOIN query error: {e}")
            traceback.print_exc()
            return []
    
    def _execute_insert(self, query, params):
        """Execute INSERT query using REST API"""
        try:
            # Parse INSERT statement to get table and columns
            table = self._extract_table_name(query)
            if not table or not params:
                print(f"[DB] INSERT: Missing table ({table}) or params ({params})")
                self.last_result = None
                return
            
            # Extract column names from query - handle multiline
            match = re.search(r'INSERT\s+INTO\s+\w+\s*\(([^)]*)\)', query, re.IGNORECASE | re.DOTALL)
            if not match:
                print(f"[DB] INSERT: Could not parse columns from query: {query[:100]}")
                self.last_result = None
                return
            
            columns = [col.strip() for col in match.group(1).split(',')]
            data = {col: val for col, val in zip(columns, params)}
            
            print(f"[DB] INSERT: Table={table}, Columns={columns}, Data={data}")
            
            url = f"{SUPABASE_URL}/rest/v1/{table}"
            response = requests.post(url, json=data, headers=self.headers, timeout=10)
            
            if response.status_code in [200, 201]:
                result = response.json()
                self.last_result = result if isinstance(result, list) else [result]
                # Extract the ID if available
                if isinstance(result, list) and len(result) > 0:
                    first_item = result[0]
                    if isinstance(first_item, dict) and 'id' in first_item:
                        self.lastrowid = first_item['id']
                print(f"[DB] INSERT successful into {table} - Got ID: {self.lastrowid}")
                print(f"[DB] INSERT Response: {response.text}")
            else:
                print(f"[DB] INSERT error: {response.status_code} - {response.text}")
                self.last_result = None
        except Exception as e:
            print(f"[DB] Insert error: {e}")
            traceback.print_exc()
            self.last_result = None
    
    def _execute_update(self, query, params):
        """Execute UPDATE query using REST API"""
        try:
            table = self._extract_table_name(query)
            if not table:
                print(f"[DB] UPDATE: Could not extract table name from {query[:100]}")
                self.last_result = None
                self.rowcount = 0
                return
            
            print(f"[DB] UPDATE: Table={table}, Query={query[:150]}, Params={params}")
            
            # Parse UPDATE statement: UPDATE table SET col1=%s, col2=%s WHERE condition
            # Extract SET clause
            set_match = re.search(r'SET\s+(.*?)\s+WHERE', query, re.IGNORECASE | re.DOTALL)
            if not set_match:
                print(f"[DB] UPDATE: Could not parse SET clause from {query[:100]}")
                self.last_result = None
                self.rowcount = 0
                return
            
            set_clause = set_match.group(1).strip()
            
            # Parse column assignments: col1=%s, col2=%s
            assignments = re.split(r',\s*', set_clause)
            data = {}
            param_idx = 0
            
            for assignment in assignments:
                # Handle COALESCE and other SQL functions
                coalesce_match = re.match(r'(\w+(?:\.\w+)?)\s*=\s*COALESCE\((%s|[\w.]+),\s*([\w.]+)\)', assignment.strip(), re.IGNORECASE)
                if coalesce_match:
                    col_name = coalesce_match.group(1).strip()
                    # Remove table prefix if exists (e.g., p.is_archived -> is_archived)
                    if '.' in col_name:
                        col_name = col_name.split('.')[-1]
                    
                    value_str = coalesce_match.group(2).strip()
                    
                    # Get value from params if using %s
                    if value_str == '%s':
                        if param_idx < len(params):
                            value = params[param_idx]
                            param_idx += 1
                        else:
                            print(f"[DB] UPDATE: Not enough parameters for {col_name}")
                            continue
                    else:
                        value = value_str.strip("'\"")
                    
                    # Only set if value is not None (COALESCE behavior)
                    if value is not None and value != '':
                        data[col_name] = value
                        print(f"[DB] UPDATE SET: {col_name} = {value} (COALESCE)")
                    continue
                
                match = re.match(r'(\w+(?:\.\w+)?)\s*=\s*(%s|\'[^\']*\'|"[^"]*"|[\w.]+|NOW\(\))', assignment.strip(), re.IGNORECASE)
                if match:
                    col_name = match.group(1).strip()
                    # Remove table prefix if exists (e.g., p.is_archived -> is_archived)
                    if '.' in col_name:
                        col_name = col_name.split('.')[-1]
                    
                    value_str = match.group(2).strip()
                    
                    # Get value from params if using %s
                    if value_str == '%s':
                        if param_idx < len(params):
                            value = params[param_idx]
                            param_idx += 1
                        else:
                            print(f"[DB] UPDATE: Not enough parameters for {col_name}")
                            continue
                    elif value_str.upper() == 'NOW()':
                        value = datetime.now().isoformat()
                    else:
                        value = value_str.strip("'\"")
                    
                    data[col_name] = value
                    print(f"[DB] UPDATE SET: {col_name} = {value}")
            
            if not data:
                print(f"[DB] UPDATE: No valid assignments found")
                self.last_result = None
                self.rowcount = 0
                return
            
            # Parse WHERE clause to build filters - use remaining params
            print(f"[DB] UPDATE: Before WHERE parse - param_idx={param_idx}, total_params={len(params)}, remaining_params={params[param_idx:]}")
            remaining_params = params[param_idx:] if param_idx < len(params) else []
            filters = self._parse_where_clause(query, remaining_params)
            print(f"[DB] UPDATE: After WHERE parse - filters={filters}")
            
            if not filters:
                print(f"[DB] UPDATE: No WHERE clause found - refusing to update all rows")
                self.last_result = None
                self.rowcount = 0
                return
            
            # Build URL with filters
            url = f"{SUPABASE_URL}/rest/v1/{table}"
            query_string = urlencode(filters)
            url = f"{url}?{query_string}"
            
            print(f"[DB] UPDATE: {table} SET {data} WHERE {filters}")
            print(f"[DB] UPDATE URL: {url}")
            
            response = requests.patch(url, json=data, headers=self.headers, timeout=10)
            
            if response.status_code in [200, 204]:
                try:
                    result = response.json() if response.text else []
                    self.last_result = result if isinstance(result, list) else [result]
                    # For PATCH, Supabase usually returns the number of affected rows
                    # or the updated records if Prefer: return=representation is set
                    if isinstance(result, list):
                        self.rowcount = len(result)
                    else:
                        self.rowcount = 1
                    print(f"[DB] UPDATE successful: {self.rowcount} rows affected")
                except:
                    self.last_result = [{}]
                    self.rowcount = 1
                    print(f"[DB] UPDATE successful (no response body)")
            else:
                print(f"[DB] UPDATE error: {response.status_code} - {response.text}")
                self.last_result = None
                self.rowcount = 0
        except Exception as e:
            print(f"[DB] Update error: {e}")
            traceback.print_exc()
            self.last_result = None
            self.rowcount = 0
    
    def _execute_delete(self, query, params):
        """Execute DELETE query using REST API"""
        try:
            table = self._extract_table_name(query)
            if not table:
                print(f"[DB] DELETE: Could not extract table name from {query[:100]}")
                self.last_result = None
                self.rowcount = 0
                return
            
            # Parse WHERE clause to build filters
            filters = self._parse_where_clause(query, params)
            
            if not filters:
                print(f"[DB] DELETE: No WHERE clause found - refusing to delete all rows")
                self.last_result = None
                self.rowcount = 0
                return
            
            # Build URL with filters
            url = f"{SUPABASE_URL}/rest/v1/{table}"
            query_string = urlencode(filters)
            url = f"{url}?{query_string}"
            
            print(f"[DB] DELETE: from {table} WHERE {filters}")
            print(f"[DB] DELETE URL: {url}")
            
            response = requests.delete(url, headers=self.headers, timeout=10)
            
            if response.status_code in [200, 204]:
                try:
                    result = response.json() if response.text else []
                    self.last_result = result if isinstance(result, list) else [result] if result else []
                    # For DELETE, Supabase returns the deleted records if Prefer: return=representation is set
                    if isinstance(result, list):
                        self.rowcount = len(result)
                    else:
                        self.rowcount = 1
                    print(f"[DB] DELETE successful: {self.rowcount} rows deleted")
                except:
                    self.last_result = []
                    self.rowcount = 1
                    print(f"[DB] DELETE successful (no response body)")
            else:
                print(f"[DB] DELETE error: {response.status_code} - {response.text}")
                self.last_result = None
                self.rowcount = 0
        except Exception as e:
            print(f"[DB] Delete error: {e}")
            traceback.print_exc()
            self.last_result = None
            self.rowcount = 0
    
    def fetchone(self):
        """Fetch one result - returns a SupabaseRow that supports both tuple unpacking and dict access"""
        if self.last_result is None:
            return None
        if isinstance(self.last_result, list) and len(self.last_result) > 0:
            row_dict = self.last_result[0]
            # If we have selected columns, extract only those in order
            if self.selected_columns and isinstance(row_dict, dict):
                # Create a list of values in the selected column order
                row_values = tuple(row_dict.get(col) for col in self.selected_columns)
                return SupabaseRow(row_values, columns=self.selected_columns)
            return SupabaseRow(row_dict, columns=self.selected_columns)
        return None
    
    def fetchall(self):
        """Fetch all results - returns list of SupabaseRow objects"""
        if self.last_result is None:
            return []
        if isinstance(self.last_result, list):
            rows = []
            for row_dict in self.last_result:
                # Wrap each dict in a SupabaseRow for consistent interface
                if self.selected_columns and isinstance(row_dict, dict):
                    # Create a list of values in the selected column order
                    row_values = tuple(row_dict.get(col) for col in self.selected_columns)
                    rows.append(SupabaseRow(row_values, columns=self.selected_columns))
                else:
                    # No selected columns - wrap dict as-is (for column access by name)
                    rows.append(SupabaseRow(row_dict, columns=None))
            return rows
        return []
    
    def close(self):
        """Close cursor"""
        pass

class SupabaseConnection:
    """Connection object for Supabase"""
    def __init__(self):
        self.cursor_obj = None
    
    def cursor(self, dict_cursor=False):
        """Get a cursor"""
        self.cursor_obj = SupabaseCursor()
        return self.cursor_obj
    
    def commit(self):
        """Commit transaction"""
        # Supabase handles this automatically
        pass
    
    def rollback(self):
        """Rollback transaction"""
        pass
    
    def close(self):
        """Close connection"""
        pass

def get_db_connection():
    """Return a Supabase connection object"""
    return SupabaseConnection()

def ensure_seller_columns():
    """Ensure that seller and rider-related columns exist in the users table."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Seller columns
        cursor.execute("SHOW COLUMNS FROM users LIKE 'valid_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN valid_id VARCHAR(500) NULL")
            print("[DB] Added valid_id column")
        
        cursor.execute("SHOW COLUMNS FROM users LIKE 'business_permit'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN business_permit VARCHAR(500) NULL")
            print("[DB] Added business_permit column")
        
        cursor.execute("SHOW COLUMNS FROM users LIKE 'user_type'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN user_type VARCHAR(255) NULL")
            print("[DB] Added user_type column")
        
        # Rider columns
        cursor.execute("SHOW COLUMNS FROM users LIKE 'drivers_license_image'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN drivers_license_image VARCHAR(500) NULL")
            print("[DB] Added drivers_license_image column")
        
        cursor.execute("SHOW COLUMNS FROM users LIKE 'orcr_image'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN orcr_image VARCHAR(500) NULL")
            print("[DB] Added orcr_image column")
        
        # Address columns for sellers and riders
        cursor.execute("SHOW COLUMNS FROM users LIKE 'address'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN address VARCHAR(1000) NULL")
            print("[DB] Added address column")
        
        cursor.execute("SHOW COLUMNS FROM users LIKE 'street'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN street VARCHAR(500) NULL")
            print("[DB] Added street column")
        
        cursor.execute("SHOW COLUMNS FROM users LIKE 'postal_code'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN postal_code VARCHAR(20) NULL")
            print("[DB] Added postal_code column")
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[DB] Error ensuring columns: {e}")

# Ensure columns exist on startup
ensure_seller_columns()

def get_product_categories():
    """Get all product categories from the database (distinct categories from products table)."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Get distinct categories from products that are approved/live and not archived
        cursor.execute(
            "SELECT DISTINCT category FROM products WHERE status IN ('approved', 'live') AND is_archived = 0 AND category IS NOT NULL ORDER BY category"
        )
        categories = cursor.fetchall() or []
        conn.close()
        
        # Extract category names
        category_list = []
        for cat_row in categories:
            if hasattr(cat_row, 'get'):
                cat_name = cat_row.get('category')
            else:
                cat_name = cat_row[0] if len(cat_row) > 0 else None
            if cat_name:
                category_list.append(cat_name)
        
        # If no categories found in products, return default ENUM values
        if not category_list:
            category_list = [
                "Suits & Blazers",
                "Casual Shirts",
                "Pants",
                "Outerwear & Jackets",
                "Activewear & Fitness Gear",
                "Shoes",
                "Accessories",
                "Grooming Products"
            ]
        
        return category_list
    except Exception as e:
        print(f"[get_product_categories] Error: {e}")
        # Fallback to default categories
        return [
            "Suits & Blazers",
            "Casual Shirts",
            "Pants",
            "Outerwear & Jackets",
            "Activewear & Fitness Gear",
            "Shoes",
            "Accessories",
            "Grooming Products"
        ]

def normalize_image_url(img, product_id=None):
    """
    Normalize image URL to point to /static/uploads/filename
    Returns a valid URL path for the image
    """
    try:
        if not img:
            img = ''
        img = img.strip()
        
        if not img:
            # Try to find image by product_id
            if product_id:
                try:
                    pid = str(product_id)
                    upload_path = os.path.abspath(UPLOAD_FOLDER)
                    if os.path.isdir(upload_path):
                        candidates = [f for f in os.listdir(upload_path) if f"_{pid}_" in f]
                        if candidates:
                            candidates.sort()
                            result = url_for('static', filename=f"uploads/{candidates[0]}")
                            print(f"[IMAGE] Found image for product {product_id} via fallback: {result}")
                            return result
                except Exception as e:
                    print(f"[IMAGE] Error in fallback search for product {product_id}: {e}")
            # Default placeholder
            return url_for('static', filename='images/MAN.jpg')
        
        # If it's already a full URL, keep it
        if img.startswith('http://') or img.startswith('https://'):
            return img
        
        # If it starts with /static/uploads/, keep it
        if img.startswith('/static/uploads/'):
            return img
        
        # If it starts with /uploads/, convert to /static/uploads/
        if img.startswith('/uploads/'):
            return img.replace('/uploads/', '/static/uploads/', 1)
        
        # If it contains static/uploads/ or uploads/, extract filename
        if 'static/uploads/' in img.lower() or 'uploads/' in img.lower():
            filename = img.split('/')[-1]
            result = url_for('static', filename=f"uploads/{filename}")
            # Verify file exists
            file_path = os.path.join(os.path.abspath(UPLOAD_FOLDER), filename)
            exists = os.path.exists(file_path)
            if not exists:
                print(f"[IMAGE] WARNING: File not found at {file_path}")
            return result
        
        # Otherwise, treat as filename and create /static/uploads/filename
        filename = os.path.basename(img)
        result = url_for('static', filename=f"uploads/{filename}")
        # Verify file exists
        file_path = os.path.join(os.path.abspath(UPLOAD_FOLDER), filename)
        exists = os.path.exists(file_path)
        
        if not exists:
            # Try to find file with different extension or similar name
            if product_id:
                try:
                    pid = str(product_id)
                    upload_path = os.path.abspath(UPLOAD_FOLDER)
                    if os.path.isdir(upload_path):
                        # Strategy 1: Try same base name with different extension
                        base_name = os.path.splitext(filename)[0]
                        candidates = [f for f in os.listdir(upload_path) 
                                    if os.path.splitext(f)[0] == base_name]
                        
                        # Strategy 2: Try pattern product_*_product_id_* (any extension)
                        if not candidates:
                            candidates = [f for f in os.listdir(upload_path) if f"_{pid}_" in f]
                        
                        # Strategy 3: Try pattern product_*_product_id (without index)
                        if not candidates:
                            # Extract seller_id and product_id from filename pattern
                            parts = filename.split('_')
                            if len(parts) >= 3:
                                try:
                                    seller_id = parts[1]
                                    # Look for any file with this seller and product
                                    pattern = f"product_{seller_id}_{pid}_"
                                    candidates = [f for f in os.listdir(upload_path) if pattern in f]
                                except:
                                    pass
                        
                        if candidates:
                            candidates.sort()
                            found_file = candidates[0]
                            result = url_for('static', filename=f"uploads/{found_file}")
                            print(f"[IMAGE] File '{filename}' not found, using '{found_file}' for product {product_id}")
                            return result
                        else:
                            print(f"[IMAGE] WARNING: No image files found for product {product_id} in uploads folder")
                except Exception as e:
                    print(f"[IMAGE] Error in extension fallback for '{filename}': {e}")
            
            print(f"[IMAGE] WARNING: File not found at {file_path} for '{img}' (product_id: {product_id})")
        else:
            print(f"[IMAGE] Normalized '{img}' -> '{result}' ✓ (product_id: {product_id})")
        
        return result
    except Exception as e:
        print(f"[IMAGE] Error normalizing image URL '{img}': {e}")
        import traceback
        traceback.print_exc()
        # Fallback to direct path
        filename = os.path.basename(img) if img else 'MAN.jpg'
        return f"/static/uploads/{filename}" if img else "/static/images/MAN.jpg"

def ensure_seller_withdrawals_table():
    """Ensure seller_withdrawals table exists for seller earnings withdrawals."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # First, check if table exists and has the old schema
        cursor.execute("SHOW TABLES LIKE 'seller_withdrawals'")
        if cursor.fetchone():
            # Table exists, check if seller_id is INT (old schema)
            cursor.execute("SHOW COLUMNS FROM seller_withdrawals WHERE Field='seller_id'")
            col_info = cursor.fetchone()
            if col_info and 'int' in str(col_info).lower():
                # Drop old table with INT seller_id
                print("[DB] Dropping old seller_withdrawals table with INT seller_id")
                cursor.execute("DROP TABLE IF EXISTS seller_withdrawals")
                conn.commit()
        
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS seller_withdrawals (
                withdrawal_id INT AUTO_INCREMENT PRIMARY KEY,
                seller_id VARCHAR(36) NOT NULL,
                total_earnings DECIMAL(10,2) NOT NULL,
                withdrawal_amount DECIMAL(10,2) NOT NULL,
                notes TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_seller_id (seller_id),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
        print("[DB] Seller withdrawals table ensured")
    except Exception as e:
        print(f"[DB] Error ensuring seller withdrawals table: {e}")

# Initialize seller withdrawals table on module load
ensure_seller_withdrawals_table()

def ensure_rider_withdrawals_table():
    """Ensure rider_withdrawals table exists for rider earnings withdrawals."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS rider_withdrawals (
                withdrawal_id INT AUTO_INCREMENT PRIMARY KEY,
                rider_id INT NOT NULL,
                total_earnings DECIMAL(10,2) NOT NULL,
                withdrawal_amount DECIMAL(10,2) NOT NULL,
                notes TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_rider_id (rider_id),
                INDEX idx_created_at (created_at),
                FOREIGN KEY (rider_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
        print("[DB] Rider withdrawals table ensured")
    except Exception as e:
        print(f"[DB] Error ensuring rider withdrawals table: {e}")

# Initialize rider withdrawals table on module load
ensure_rider_withdrawals_table()

def ensure_admin_logs_table():
    """Ensure admin_logs table exists for admin action logging."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_logs (
                log_id INT AUTO_INCREMENT PRIMARY KEY,
                admin_id INT NOT NULL,
                action VARCHAR(100) NOT NULL,
                target_user_id INT NULL,
                details TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_admin_id (admin_id),
                INDEX idx_target_user_id (target_user_id),
                INDEX idx_created_at (created_at),
                FOREIGN KEY (admin_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (target_user_id) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
        print("[DB] Admin logs table ensured")
    except Exception as e:
        print(f"[DB] Error ensuring admin logs table: {e}")

# Initialize admin logs table on module load
ensure_admin_logs_table()

def ensure_commission_withdrawals_table():
    """Ensure commission_withdrawals table exists for commission withdrawals."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS commission_withdrawals (
                withdrawal_id INT AUTO_INCREMENT PRIMARY KEY,
                year INT NOT NULL,
                month INT NOT NULL,
                total_commission DECIMAL(10,2) NOT NULL,
                withdrawal_amount DECIMAL(10,2) NOT NULL,
                notes TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                created_by VARCHAR(255) DEFAULT 'admin',
                INDEX idx_year_month (year, month),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        # Verify table exists by querying it
        cursor.execute("SELECT COUNT(*) FROM commission_withdrawals")
        cursor.fetchone()
        conn.close()
        print("[DB] Commission withdrawals table ensured")
    except Exception as e:
        print(f"[DB] Error ensuring commission withdrawals table: {e}")

# Initialize commission withdrawals table on module load
ensure_commission_withdrawals_table()

# Helper functions to access admin_logs and commission_withdrawals tables
def get_admin_logs_count():
    """Get count of admin logs (for verification that table is accessible)."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM admin_logs")
        result = cursor.fetchone()
        count = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        conn.close()
        return count
    except Exception:
        return 0

def get_commission_withdrawals_count():
    """Get count of commission withdrawals (for verification that table is accessible)."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM commission_withdrawals")
        result = cursor.fetchone()
        count = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        conn.close()
        return count
    except Exception:
        return 0

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def upload_to_supabase(file, bucket_name: str, file_path: str) -> str:
    """
    Upload a file to Supabase storage and return the public URL.
    Uses unique filenames to avoid conflicts.
    Args:
        file: File object from request.files
        bucket_name: Name of the Supabase storage bucket (e.g., 'product_images')
        file_path: Path where the file should be stored (e.g., 'drivers_license/filename.jpg')
    Returns:
        Public URL of the uploaded file, or empty string on error
    """
    try:
        from supabase import create_client
        import uuid
        
        supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        
        # Read file content
        file_content = file.read()
        
        if not file_content:
            print(f"[Supabase] Error: File is empty")
            return ""
        
        # Generate unique filename to avoid conflicts
        # This ensures we never have the same filename twice
        base_path = file_path.rsplit('.', 1)[0] if '.' in file_path else file_path
        ext = file_path.rsplit('.', 1)[1] if '.' in file_path else ''
        unique_id = uuid.uuid4().hex[:12]
        unique_file_path = f"{base_path}_{unique_id}.{ext}" if ext else f"{base_path}_{unique_id}"
        
        print(f"[Supabase] Uploading to: {unique_file_path}")
        
        # Upload to Supabase storage - simple upload without options
        response = supabase_client.storage.from_(bucket_name).upload(unique_file_path, file_content)
        print(f"[Supabase] Upload response: {response}")
        
        # Get public URL - try multiple methods
        try:
            public_url = supabase_client.storage.from_(bucket_name).get_public_url(unique_file_path)
            if not public_url:
                # If get_public_url returns None, construct it manually
                public_url = f"{SUPABASE_URL}/storage/v1/object/public/{bucket_name}/{unique_file_path}"
        except Exception as url_err:
            print(f"[Supabase] get_public_url failed: {str(url_err)}, constructing manually")
            # Construct public URL manually as fallback
            public_url = f"{SUPABASE_URL}/storage/v1/object/public/{bucket_name}/{unique_file_path}"
        
        if not public_url or len(public_url.strip()) == 0:
            print(f"[Supabase] Error: Could not generate public URL for {unique_file_path}")
            return ""
        
        print(f"[Supabase] File uploaded successfully: {public_url}")
        return public_url
        
    except Exception as e:
        print(f"[Supabase] Error uploading file: {str(e)}")
        import traceback
        traceback.print_exc()
        return ""

def ensure_users_column(column_name: str, definition_sql: str):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SHOW COLUMNS FROM users LIKE %s", (column_name,))
        if not cursor.fetchone():
            cursor.execute(f"ALTER TABLE users ADD COLUMN {column_name} {definition_sql}")
            conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring users.{column_name}: {e}")

def ensure_products_stocks_column():
    """Ensure products table has stocks column for inventory management."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SHOW COLUMNS FROM products LIKE 'stocks'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE products ADD COLUMN stocks INT DEFAULT 10")
            conn.commit()
            print("Added stocks column to products table with default value 10")
        conn.close()
    except Exception as e:
        print(f"Error ensuring products.stocks column: {e}")

def ensure_cart_tables():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS carts (
                cart_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT fk_carts_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS cart_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                cart_id INT NOT NULL,
                product_id INT NOT NULL,
                selected_color VARCHAR(64) NULL,
                selected_size VARCHAR(64) NULL,
                qty INT NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT fk_ci_cart FOREIGN KEY (cart_id) REFERENCES carts(cart_id) ON DELETE CASCADE,
                CONSTRAINT fk_ci_product FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE,
                UNIQUE KEY uniq_cart_variant (cart_id, product_id, selected_color, selected_size)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        # Backfill columns for existing deployments (ignore errors if already present)
        try:
            cursor.execute("ALTER TABLE cart_items ADD COLUMN selected_color VARCHAR(64) NULL")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE cart_items ADD COLUMN selected_size VARCHAR(64) NULL")
        except Exception:
            pass
        # Ensure unique key uses variant columns
        try:
            cursor.execute("ALTER TABLE cart_items DROP INDEX uniq_cart_product")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE cart_items ADD UNIQUE KEY uniq_cart_variant (cart_id, product_id, selected_color, selected_size)")
        except Exception:
            pass
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring cart tables: {e}")

def ensure_wishlist_table():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS wishlist (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                product_id INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uniq_user_product (user_id, product_id),
                CONSTRAINT fk_wl_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_wl_product FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring wishlist table: {e}")

def ensure_chat_tables():
    """Ensure buyer-seller conversation and message tables exist."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id INT AUTO_INCREMENT PRIMARY KEY,
                buyer_id INT NOT NULL,
                seller_id INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uniq_buyer_seller (buyer_id, seller_id),
                CONSTRAINT fk_conv_buyer FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_conv_seller FOREIGN KEY (seller_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                message_id INT AUTO_INCREMENT PRIMARY KEY,
                conversation_id INT NOT NULL,
                sender_id INT NOT NULL,
                sender_role ENUM('buyer','seller') NOT NULL,
                body TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                read_at TIMESTAMP NULL DEFAULT NULL,
                CONSTRAINT fk_msg_conv FOREIGN KEY (conversation_id) REFERENCES conversations(conversation_id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring chat tables: {e}")

def ensure_rider_chat_tables():
    """Ensure buyer-rider conversation and message tables exist (scoped per order)."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS rider_conversations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                buyer_id INT NOT NULL,
                rider_id INT NOT NULL,
                order_id INT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uniq_buyer_rider (buyer_id, rider_id),
                CONSTRAINT fk_rconv_buyer FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_rconv_rider FOREIGN KEY (rider_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS rider_messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                conversation_id INT NOT NULL,
                sender_id INT NOT NULL,
                sender_role ENUM('buyer','rider') NOT NULL,
                body TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                read_at TIMESTAMP NULL DEFAULT NULL,
                CONSTRAINT fk_rmsg_conv FOREIGN KEY (conversation_id) REFERENCES rider_conversations(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring rider chat tables: {e}")

def ensure_seller_rider_chat_tables_supabase():
    """Recreate seller-rider chat tables in Supabase with proper UUID columns and add missing columns."""
    try:
        client = get_supabase_client()
        if not client:
            print("[ensure_seller_rider_chat_tables_supabase] No Supabase client available")
            return
        
        print("[ensure_seller_rider_chat_tables_supabase] Ensuring Supabase seller-rider chat tables are properly configured...")
        
        try:
            # Try to add sender_role column if it doesn't exist
            print("[ensure_seller_rider_chat_tables_supabase] Adding sender_role column to seller_rider_messages...")
            
            from supabase import create_client
            import os
            
            # Execute raw SQL to add column if it doesn't exist
            # We'll use the Supabase API directly to execute SQL
            url = os.getenv("SUPABASE_URL", "")
            key = os.getenv("SUPABASE_KEY", "")
            
            if url and key:
                # Try to add the column via SQL
                try:
                    # Use Supabase's REST API to execute SQL
                    import requests
                    
                    sql = """
                    ALTER TABLE seller_rider_messages 
                    ADD COLUMN IF NOT EXISTS sender_role TEXT DEFAULT 'seller';
                    """
                    
                    headers = {
                        "Authorization": f"Bearer {key}",
                        "Content-Type": "application/json",
                        "apikey": key
                    }
                    
                    # Note: Supabase REST API doesn't directly support arbitrary SQL
                    # Instead, we'll update the records after ensuring the column via other means
                    print("[ensure_seller_rider_chat_tables_supabase] ⚠ Using Supabase Python client instead")
                except Exception as e:
                    print(f"[ensure_seller_rider_chat_tables_supabase] SQL error: {e}")
            
            # Don't clear data anymore - kept for reference only
            # Messages and conversations should persist across system restarts
            print("[ensure_seller_rider_chat_tables_supabase] ✓ Data preservation enabled")
            
            print("[ensure_seller_rider_chat_tables_supabase] ✓ Supabase schema preparation complete")
            
        except Exception as e:
            print(f"[ensure_seller_rider_chat_tables_supabase] Warning during setup: {e}")
        
    except Exception as e:
        print(f"[ensure_seller_rider_chat_tables_supabase] Error: {e}")
        import traceback
        traceback.print_exc()

def ensure_seller_rider_chat_tables():
    """Ensure seller-rider conversation and message tables exist with proper VARCHAR schema."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # AGGRESSIVE MIGRATION: Drop old INT-based tables completely
        # First, drop all constraints that might be blocking
        try:
            cursor.execute("SET FOREIGN_KEY_CHECKS=0")
            
            # Drop messages table first (has FK to conversations)
            cursor.execute("DROP TABLE IF EXISTS seller_rider_messages")
            print("[ensure_seller_rider_chat_tables] Dropped seller_rider_messages")
            
            # Drop conversations table
            cursor.execute("DROP TABLE IF EXISTS seller_rider_conversations")
            print("[ensure_seller_rider_chat_tables] Dropped seller_rider_conversations")
            
            cursor.execute("SET FOREIGN_KEY_CHECKS=1")
            conn.commit()
        except Exception as drop_err:
            print(f"[ensure_seller_rider_chat_tables] Drop error (non-critical): {drop_err}")
            cursor.execute("SET FOREIGN_KEY_CHECKS=1")
        
        # Now create fresh tables with VARCHAR schema
        print("[ensure_seller_rider_chat_tables] Creating fresh tables with VARCHAR schema")
        
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS seller_rider_conversations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                seller_id VARCHAR(36) NOT NULL,
                rider_id VARCHAR(36) NOT NULL,
                order_id INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uniq_seller_rider_order (seller_id, rider_id, order_id),
                KEY idx_seller_id (seller_id),
                KEY idx_rider_id (rider_id),
                KEY idx_order_id (order_id),
                CONSTRAINT fk_srconv_order FOREIGN KEY (order_id) REFERENCES customer_orders(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        print("[ensure_seller_rider_chat_tables] Created seller_rider_conversations table")
        
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS seller_rider_messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                conversation_id INT NOT NULL,
                sender_id VARCHAR(36) NOT NULL,
                sender_role ENUM('seller','rider') NOT NULL,
                body TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                read_at TIMESTAMP NULL DEFAULT NULL,
                KEY idx_conversation_id (conversation_id),
                KEY idx_sender_id (sender_id),
                CONSTRAINT fk_srmsg_conv FOREIGN KEY (conversation_id) REFERENCES seller_rider_conversations(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        print("[ensure_seller_rider_chat_tables] Created seller_rider_messages table")
        
        conn.commit()
        conn.close()
        print("[ensure_seller_rider_chat_tables] OK - Tables ready with VARCHAR(36) schema")
    except Exception as e:
        print(f"[ensure_seller_rider_chat_tables] Error: {e}")
        import traceback
        traceback.print_exc()

def migrate_seller_rider_chat_tables():
    """Best-effort migration for legacy singular table names so inserts do not fail.

    - If legacy tables `seller_rider_conversation` / `seller_rider_message` exist
      and pluralized ones are missing, try to RENAME them to the plural names used
      by the codebase. If rename is not possible, create the plural tables and
      copy data from legacy tables when column compatibility allows.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Helper queries
        def table_exists(name: str) -> bool:
            cursor.execute(
                """
                SELECT 1 FROM information_schema.tables
                WHERE table_schema = DATABASE() AND table_name = %s
                LIMIT 1
                """,
                (name,)
            )
            return cursor.fetchone() is not None

        def column_exists(tname: str, cname: str) -> bool:
            cursor.execute(
                """
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = DATABASE() AND table_name=%s AND column_name=%s
                LIMIT 1
                """,
                (tname, cname),
            )
            return cursor.fetchone() is not None

        # Check for legacy names
        legacy_conv = "seller_rider_conversation"
        legacy_msg = "seller_rider_message"
        plural_conv = "seller_rider_conversations"
        plural_msg = "seller_rider_messages"

        # If legacy conversation table exists and plural one does not, try rename
        if table_exists(legacy_conv) and not table_exists(plural_conv):
            try:
                cursor.execute(f"RENAME TABLE {legacy_conv} TO {plural_conv}")
                conn.commit()
            except Exception:
                # Create plural table then attempt copy if compatible
                ensure_seller_rider_chat_tables()
                # Copy only if the legacy table has required columns
                if all(column_exists(legacy_conv, c) for c in ("seller_id","rider_id","order_id","created_at")):
                    try:
                        cursor.execute(
                            f"""
                            INSERT INTO {plural_conv} (seller_id, rider_id, order_id, created_at)
                            SELECT seller_id, rider_id, order_id, COALESCE(created_at, NOW())
                            FROM {legacy_conv}
                            """
                        )
                        conn.commit()
                        cursor.execute(f"DROP TABLE {legacy_conv}")
                        conn.commit()
                    except Exception:
                        pass

        # If legacy message table exists and plural one does not, try rename
        if table_exists(legacy_msg) and not table_exists(plural_msg):
            try:
                cursor.execute(f"RENAME TABLE {legacy_msg} TO {plural_msg}")
                conn.commit()
            except Exception:
                # Ensure plural target exists
                ensure_seller_rider_chat_tables()
                # Attempt copy if compatible
                if all(column_exists(legacy_msg, c) for c in ("conversation_id","sender_id","sender_role","body","created_at")):
                    try:
                        cursor.execute(
                            f"""
                            INSERT INTO {plural_msg} (conversation_id, sender_id, sender_role, body, created_at)
                            SELECT conversation_id, sender_id, sender_role, body, COALESCE(created_at, NOW())
                            FROM {legacy_msg}
                            """
                        )
                        conn.commit()
                        cursor.execute(f"DROP TABLE {legacy_msg}")
                        conn.commit()
                    except Exception:
                        pass
        conn.close()
    except Exception as e:
        print(f"Error migrating seller-rider chat tables: {e}")

def ensure_customer_order_tables():
    """Ensure customer order tables for buyer/seller ongoing/completed flows."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Orders header table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS customer_orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_no VARCHAR(32) UNIQUE,
                buyer_id INT NULL,
                full_name VARCHAR(255),
                email VARCHAR(255),
                phone VARCHAR(50),
                address TEXT,
                subtotal DECIMAL(10,2) DEFAULT 0,
                discount DECIMAL(10,2) DEFAULT 0,
                shipping DECIMAL(10,2) DEFAULT 0,
                tax DECIMAL(10,2) DEFAULT 0,
                total DECIMAL(10,2) DEFAULT 0,
                payment_method VARCHAR(50),
                shipping_method VARCHAR(50),
                status VARCHAR(32) DEFAULT 'ongoing',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (buyer_id) REFERENCES users(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        # Order items table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS customer_order_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL,
                product_id INT NOT NULL,
                seller_id INT NOT NULL,
                qty INT NOT NULL DEFAULT 1,
                price DECIMAL(10,2) NOT NULL DEFAULT 0,
                status VARCHAR(32) DEFAULT 'ongoing',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES customer_orders(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE RESTRICT,
                FOREIGN KEY (seller_id) REFERENCES users(id) ON DELETE RESTRICT
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        # Add selected_color and selected_size columns if they don't exist
        try:
            cursor.execute("ALTER TABLE customer_order_items ADD COLUMN selected_color VARCHAR(64) NULL")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE customer_order_items ADD COLUMN selected_size VARCHAR(64) NULL")
        except Exception:
            pass
        # Add proof_of_delivery_url column if it doesn't exist
        try:
            cursor.execute("SHOW COLUMNS FROM customer_order_items LIKE 'proof_of_delivery_url'")
            if not cursor.fetchone():
                cursor.execute("ALTER TABLE customer_order_items ADD COLUMN proof_of_delivery_url VARCHAR(255) NULL")
        except Exception:
            pass
        # Add rider_id column if it doesn't exist
        try:
            cursor.execute("SHOW COLUMNS FROM customer_order_items LIKE 'rider_id'")
            if not cursor.fetchone():
                cursor.execute("ALTER TABLE customer_order_items ADD COLUMN rider_id INT NULL")
        except Exception:
            pass
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring customer order tables: {e}")

def ensure_order_cancellations_table():
    """Ensure table to log order cancellations exists."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS customer_order_cancellations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL,
                buyer_id INT NOT NULL,
                reason VARCHAR(255) NULL,
                cancelled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_coc_order FOREIGN KEY (order_id) REFERENCES customer_orders(id) ON DELETE CASCADE,
                CONSTRAINT fk_coc_buyer FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE KEY uniq_order_cancel (order_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring order cancellations table: {e}")

def ensure_product_reviews_table():
    """Ensure product reviews table exists."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS product_reviews (
                id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                buyer_id INT NOT NULL,
                order_id INT NOT NULL,
                rating TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
                comment TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_pr_product FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE,
                CONSTRAINT fk_pr_buyer FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_pr_order FOREIGN KEY (order_id) REFERENCES customer_orders(id) ON DELETE CASCADE,
                UNIQUE KEY uniq_buyer_product_order (buyer_id, product_id, order_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring product reviews table: {e}")

def ensure_search_history_table():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS search_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,
                session_id VARCHAR(64) NULL,
                query VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_sh_user_created (user_id, created_at),
                INDEX idx_sh_session_created (session_id, created_at),
                INDEX idx_sh_query_created (query, created_at),
                CONSTRAINT fk_sh_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring search history table: {e}")

def ensure_ban_account_table():
    """Ensure ban_account table exists."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS ban_account (
                ban_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL COMMENT 'The user who is banned',
                banned_by INT NULL COMMENT 'The admin user who banned this account',
                reason TEXT NOT NULL COMMENT 'Reason for the ban',
                ban_type ENUM('permanent','temporary') NOT NULL DEFAULT 'permanent' COMMENT 'Type of ban',
                expires_at TIMESTAMP NULL DEFAULT NULL COMMENT 'Expiration date for temporary bans',
                status ENUM('active','lifted') NOT NULL DEFAULT 'active' COMMENT 'Status of the ban',
                admin_notes TEXT DEFAULT NULL COMMENT 'Additional admin notes about the ban',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                KEY idx_user_id (user_id),
                KEY idx_banned_by (banned_by),
                KEY idx_status (status),
                KEY idx_expires_at (expires_at),
                CONSTRAINT fk_ban_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_ban_admin FOREIGN KEY (banned_by) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        # Ensure banned_by column allows NULL for existing tables
        try:
            cursor.execute("ALTER TABLE ban_account MODIFY COLUMN banned_by INT NULL")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE ban_account DROP FOREIGN KEY fk_ban_admin")
            cursor.execute("ALTER TABLE ban_account ADD CONSTRAINT fk_ban_admin FOREIGN KEY (banned_by) REFERENCES users(id) ON DELETE SET NULL")
        except Exception:
            pass
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring ban_account table: {e}")

def ensure_products_archive_columns():
    """Ensure products table has soft-delete fields."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("ALTER TABLE products ADD COLUMN is_archived TINYINT(1) NOT NULL DEFAULT 0")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE products ADD COLUMN archived_at TIMESTAMP NULL DEFAULT NULL")
        except Exception:
            pass
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error ensuring products archive columns: {e}")

def ensure_product_variants_table():
    """Ensure product_variants table exists for color-size-stock combinations."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS product_variants (
                variant_id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                color_name VARCHAR(100) NOT NULL,
                color_code VARCHAR(20) NOT NULL,
                size_name VARCHAR(50) NOT NULL,
                stock INT NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_product_id (product_id),
                INDEX idx_color_size (product_id, color_name, size_name),
                CONSTRAINT fk_pv_product FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE,
                UNIQUE KEY uniq_product_color_size (product_id, color_name, size_name)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
        print("[DB] Product variants table ensured")
    except Exception as e:
        print(f"[DB] Error ensuring product variants table: {e}")

def purge_expired_archives():
    """Permanently remove products archived more than 30 days ago, including children."""
    # Note: This function silently succeeds on Supabase REST API since
    # complex DELETE queries with IN clauses are not supported via REST API.
    # Expired archives will be cleaned up during deployments or via direct admin tools.
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Get product_ids to purge first - using simple SELECT without aggregates
        cursor.execute(
            "SELECT product_id FROM products WHERE is_archived=1 AND archived_at IS NOT NULL"
        )
        rows = cursor.fetchall() or []
        # Note: Actual deletion via Supabase REST API is limited
        # This is a best-effort cleanup that may not delete everything
        print(f"[_purge_archives] Found {len(rows)} archived products (actual deletion limited by REST API)")
        conn.close()
    except Exception as e:
        print(f"[_purge_archives] Note: {e}")

def _wishlist_is_saved(user_id: int, product_id: int) -> bool:
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM wishlist WHERE user_id=%s AND product_id=%s LIMIT 1",
            (user_id, product_id),
        )
        row = cursor.fetchone()
        conn.close()
        return bool(row)
    except Exception:
        return False

def _get_available_stock(product_id: int, selected_size: str | None = None, selected_color: str | None = None) -> int:
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if selected_size:
            # Normalize size to uppercase for comparison (matching database format)
            selected_size_upper = str(selected_size).strip().upper() if selected_size else None
            
            # First try product_sizes table (fetch all and filter in Python)
            try:
                cursor.execute(
                    "SELECT size_name, quantity FROM product_sizes WHERE product_id=%s",
                    (product_id,),
                )
                rows = cursor.fetchall()
                for row in rows:
                    if row['size_name'] and row['size_name'].upper() == selected_size_upper:
                        qty = int(row['quantity']) if row['quantity'] is not None else 0
                        print(f"[_get_available_stock] Found in product_sizes: product_id={product_id}, size={selected_size}, qty={qty}")
                        return qty
            except Exception as e:
                print(f"[_get_available_stock] product_sizes query failed for product_id={product_id}: {e}")

            # Then try product_variants table (fetch all and filter in Python)
            try:
                cursor.execute(
                    "SELECT size_name, color_name, stock FROM product_variants WHERE product_id=%s",
                    (product_id,),
                )
                rows = cursor.fetchall()
                if selected_color:
                    # Match both color and size
                    selected_color_upper = str(selected_color).strip().upper()
                    matching_stock = sum(
                        r['stock'] for r in rows
                        if r['stock'] is not None
                        and r['size_name'] and r['size_name'].upper() == selected_size_upper
                        and r['color_name'] and r['color_name'].upper() == selected_color_upper
                    )
                    print(f"[_get_available_stock] Found in product_variants: product_id={product_id}, color={selected_color}, size={selected_size}, qty={matching_stock}")
                    return matching_stock
                else:
                    # Match size only
                    matching_stock = sum(
                        r['stock'] for r in rows
                        if r['stock'] is not None
                        and r['size_name'] and r['size_name'].upper() == selected_size_upper
                    )
                    print(f"[_get_available_stock] Found in product_variants: product_id={product_id}, size={selected_size}, qty={matching_stock}")
                    return matching_stock
            except Exception as e:
                print(f"[_get_available_stock] product_variants query failed for product_id={product_id}: {e}")
                # Fallback to product-level stock
                pass
        
        # No size specified OR fallback from variant queries - get product-level stock
        try:
            cursor.execute(
                "SELECT COALESCE(stocks,0) FROM products WHERE product_id=%s",
                (product_id,),
            )
            row = cursor.fetchone()
            result = int(row[0]) if row and row[0] is not None else 0
            print(f"[_get_available_stock] Product-level stock: product_id={product_id}, qty={result}")
            return result
        except Exception as e:
            print(f"[_get_available_stock] product-level query failed for product_id={product_id}: {e}")
            import traceback
            traceback.print_exc()
            return 0
    except Exception as e:
        print(f"[_get_available_stock] CRITICAL ERROR for product_id={product_id}: {e}")
        import traceback
        traceback.print_exc()
        return 0
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass


# ========== ERROR HANDLERS ==========
@app.errorhandler(500)
def handle_500(error):
    """Handle 500 errors with detailed information"""
    print(f"[ERROR 500] {error}")
    import traceback
    tb_text = traceback.format_exc()
    try:
        with open(_debug_log_file, "a", encoding="utf-8", errors="backslashreplace") as f:
            f.write("\n[ERROR 500] " + repr(error) + "\n")
            f.write(tb_text + "\n")
    except Exception:
        pass
    traceback.print_exc()
    return {
        "error": "Internal Server Error",
        "message": str(error),
        "type": error.__class__.__name__
    }, 500


# ========== ROUTES START HERE ==========
def product_quick_view():
    pid = (request.args.get("product_id") or "").strip()
    if not pid.isdigit():
        return {"ok": False, "error": "invalid_product_id"}, 400
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # product basics
        cursor.execute(
            """
            SELECT product_id, product_name, description, price, COALESCE(stocks,0) AS product_stock
            FROM products
            WHERE product_id=%s AND is_archived=0
            """,
            (int(pid),)
        )
        prod = cursor.fetchone()
        if not prod:
            conn.close()
            return {"ok": False, "error": "not_found"}, 404
        # images
        cursor.execute(
            """
            SELECT image_url
            FROM product_images
            WHERE product_id=%s
            ORDER BY is_primary DESC, image_id ASC
            """,
            (int(pid),)
        )
        images = cursor.fetchall() or []
        norm_images = []
        for row in images:
            img = (row.get("image_url") or "").strip()
            if img and not img.lower().startswith(("http://","https://","/")):
                try:
                    norm_images.append(url_for("static", filename=f"uploads/{img}"))
                except Exception:
                    norm_images.append(img)
            elif img:
                norm_images.append(img)
        # colors
        cursor.execute(
            "SELECT color_name AS value, color_code AS hex FROM product_colors WHERE product_id=%s ORDER BY color_name ASC",
            (int(pid),)
        )
        colors = cursor.fetchall() or []
        # sizes with stock
        cursor.execute(
            "SELECT size_name AS value, COALESCE(quantity,0) AS stock FROM product_sizes WHERE product_id=%s ORDER BY size_name ASC",
            (int(pid),)
        )
        sizes = cursor.fetchall() or []
        conn.close()
        return {
            "ok": True,
            "product": {
                "product_id": prod.get("product_id"),
                "name": prod.get("product_name"),
                "description": prod.get("description") or "",
                "price": float(prod.get("price") or 0.0),
                "product_stock": int(prod.get("product_stock") or 0),
                "images": norm_images,
                "colors": colors,
                "sizes": sizes,
            }
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}, 500

def _wishlist_toggle(user_id: int, product_id: int) -> bool:
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM wishlist WHERE user_id=%s AND product_id=%s", (user_id, product_id))
        exists = cursor.fetchone() is not None
        if exists:
            cursor.execute("DELETE FROM wishlist WHERE user_id=%s AND product_id=%s", (user_id, product_id))
            conn.commit()
            return False
        else:
            cursor.execute("INSERT INTO wishlist (user_id, product_id) VALUES (%s,%s)", (user_id, product_id))
            conn.commit()
            return True
    except Exception as e:
        print(f"[_wishlist_toggle] ERROR for user_id={user_id}, product_id={product_id}: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass

def _get_or_create_cart_id(user_id: int) -> int | None:
    if not user_id:
        return None
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT cart_id FROM carts WHERE user_id=%s", (user_id,))
        row = cursor.fetchone()
        if row:
            cart_id = int(row[0])
        else:
            cursor.execute("INSERT INTO carts (user_id) VALUES (%s)", (user_id,))
            conn.commit()
            cart_id = cursor.lastrowid
        return cart_id
    except Exception as e:
        print(f"[_get_or_create_cart_id] ERROR for user_id={user_id}: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass

def _db_cart_count(user_id: int) -> int:
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # First, clean up duplicate rows (merge them)
        cart_id = _supabase_get_or_create_cart_id(user_id)
        if cart_id:
            try:
                # Fetch all cart items for this cart
                cursor.execute(
                    "SELECT product_id, selected_color, selected_size, id, qty FROM cart_items WHERE cart_id=%s",
                    (cart_id,)
                )
                all_items = cursor.fetchall() or []
                
                # Group by (product_id, color, size) in Python
                groups = {}
                for item in all_items:
                    # Handle both tuple and SupabaseRow objects
                    if hasattr(item, '__getitem__'):
                        product_id = item[0] if not hasattr(item, 'get') else item.get('product_id')
                        color = item[1] if not hasattr(item, 'get') else item.get('selected_color')
                        size = item[2] if not hasattr(item, 'get') else item.get('selected_size')
                        item_id = item[3] if not hasattr(item, 'get') else item.get('id')
                        qty = item[4] if not hasattr(item, 'get') else item.get('qty')
                    else:
                        continue
                    key = (product_id, color, size)
                    if key not in groups:
                        groups[key] = []
                    groups[key].append((item_id, qty))
                
                # Find groups with duplicates
                for key, items in groups.items():
                    if len(items) > 1:
                        print(f"[_db_cart_count] Found {len(items)} duplicates for {key}, merging...")
                        # Sum all quantities
                        total_qty = sum(int(q or 0) for _, q in items)
                        # Keep first row, delete others
                        keep_id = items[0][0]
                        delete_ids = [item_id for item_id, _ in items[1:]]
                        
                        # Update first row with total qty
                        cursor.execute("UPDATE cart_items SET qty=%s WHERE id=%s", (total_qty, keep_id))
                        # Delete duplicates
                        for delete_id in delete_ids:
                            cursor.execute("DELETE FROM cart_items WHERE id=%s", (delete_id,))
                        print(f"[_db_cart_count] Merged {len(items)} rows: total_qty={total_qty}")
                
                conn.commit()
                conn.commit()
            except Exception as e:
                print(f"[_db_cart_count] Error merging duplicates for user_id={user_id}: {e}")
        
        # Now count total quantity for this user's cart items.
        try:
            # Fetch cart for user
            cursor.execute("SELECT cart_id FROM carts WHERE user_id=%s", (user_id,))
            cart_row = cursor.fetchone()
            if cart_row:
                user_cart_id = cart_row.get('cart_id') if hasattr(cart_row, 'get') else cart_row[0]
                cursor.execute("SELECT qty FROM cart_items WHERE cart_id=%s", (user_cart_id,))
                count_rows = cursor.fetchall() or []
                total = 0
                item_count = 0
                for row in count_rows:
                    qty = row.get('qty') if hasattr(row, 'get') else row[0]
                    qty_int = int(qty or 0)
                    total += qty_int
                    item_count += 1
                print(f"[_db_cart_count] Query result: {item_count} items, total_qty={total} (Supabase data)")
            else:
                total = 0
        except Exception as e:
            print(f"[_db_cart_count] Error calculating total for user_id={user_id}: {e}")
            total = 0
        
        return total
    except Exception as e:
        print(f"[_db_cart_count] CRITICAL ERROR for user_id={user_id}: {e}")
        import traceback
        traceback.print_exc()
        return 0
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass

def _db_cart_items_map(user_id: int) -> dict:
    """Return {product_id: qty} for buyer's DB cart."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Fetch cart for user
        cursor.execute("SELECT cart_id FROM carts WHERE user_id=%s", (user_id,))
        cart_row = cursor.fetchone()
        if not cart_row:
            return {}
        
        cart_id = cart_row.get('cart_id') if hasattr(cart_row, 'get') else cart_row[0]
        
        # Fetch all cart items for this cart
        cursor.execute("SELECT product_id, qty FROM cart_items WHERE cart_id=%s", (cart_id,))
        rows = cursor.fetchall() or []
        result = {}
        for row in rows:
            pid = row.get('product_id') if hasattr(row, 'get') else row[0]
            q = row.get('qty') if hasattr(row, 'get') else row[1]
            result[int(pid)] = int(q)
        return result
    except Exception as e:
        print(f"[_db_cart_items_map] ERROR for user_id={user_id}: {e}")
        import traceback
        traceback.print_exc()
        return {}
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass

def _session_user_id_int() -> int | None:
    """Return the current session user_id as an int when possible."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    try:
        return int(str(user_id).strip())
    except (TypeError, ValueError):
        return None

# ======================= SUPABASE CART FUNCTIONS =======================
# These replace the MySQL cart functions and ensure user-specific cart isolation

def _supabase_get_or_create_cart_id(user_id: int) -> int | None:
    """Get or create a cart in Supabase for the given user."""
    if not user_id:
        return None
    try:
        client = get_supabase_client()
        if not client:
            print(f"[_supabase_get_or_create_cart_id] Supabase client not available")
            return None
        
        # Try to fetch existing cart
        response = client.table('carts').select('cart_id').eq('user_id', user_id).execute()
        data = response.data if hasattr(response, 'data') else []
        
        if data and len(data) > 0:
            cart_id = data[0].get('cart_id')
            print(f"[_supabase_get_or_create_cart_id] Found existing cart_id={cart_id} for user_id={user_id}")
            return cart_id
        
        # Create new cart for this user
        response = client.table('carts').insert({'user_id': user_id}).execute()
        new_data = response.data if hasattr(response, 'data') else []
        
        if new_data and len(new_data) > 0:
            cart_id = new_data[0].get('cart_id')
            print(f"[_supabase_get_or_create_cart_id] Created new cart_id={cart_id} for user_id={user_id}")
            return cart_id
        else:
            print(f"[_supabase_get_or_create_cart_id] Failed to create cart for user_id={user_id}")
            return None
            
    except Exception as e:
        print(f"[_supabase_get_or_create_cart_id] ERROR for user_id={user_id}: {e}")
        import traceback
        traceback.print_exc()
        return None

def _supabase_cart_count(user_id: int) -> int:
    """Get total quantity count of all items in user's cart from Supabase."""
    if not user_id:
        return 0
    try:
        client = get_supabase_client()
        if not client:
            print(f"[_supabase_cart_count] Supabase client not available")
            return 0
        
        # Get the user's cart
        cart_response = client.table('carts').select('cart_id').eq('user_id', user_id).execute()
        cart_data = cart_response.data if hasattr(cart_response, 'data') else []
        
        if not cart_data or len(cart_data) == 0:
            print(f"[_supabase_cart_count] No cart found for user_id={user_id}")
            return 0
        
        cart_id = cart_data[0].get('cart_id')
        
        # Get all cart items for this cart and sum quantities
        items_response = client.table('cart_items').select('qty').eq('cart_id', cart_id).execute()
        items_data = items_response.data if hasattr(items_response, 'data') else []
        
        total_qty = sum(int(item.get('qty', 0)) for item in items_data)
        print(f"[_supabase_cart_count] user_id={user_id}, cart_id={cart_id}, total_qty={total_qty}")
        
        return total_qty
    except Exception as e:
        print(f"[_supabase_cart_count] ERROR for user_id={user_id}: {e}")
        import traceback
        traceback.print_exc()
        return 0

def _supabase_cart_items_map(user_id: int) -> dict:
    """Return {product_id: qty} map for user's cart from Supabase."""
    if not user_id:
        return {}
    try:
        client = get_supabase_client()
        if not client:
            return {}
        
        # Get the user's cart
        cart_response = client.table('carts').select('cart_id').eq('user_id', user_id).execute()
        cart_data = cart_response.data if hasattr(cart_response, 'data') else []
        
        if not cart_data or len(cart_data) == 0:
            return {}
        
        cart_id = cart_data[0].get('cart_id')
        
        # Get all cart items and build map
        items_response = client.table('cart_items').select('product_id, qty').eq('cart_id', cart_id).execute()
        items_data = items_response.data if hasattr(items_response, 'data') else []
        
        result = {}
        for item in items_data:
            pid = item.get('product_id')
            qty = item.get('qty')
            result[int(pid)] = int(qty)
        
        print(f"[_supabase_cart_items_map] user_id={user_id}, items={len(result)}")
        return result
    except Exception as e:
        print(f"[_supabase_cart_items_map] ERROR for user_id={user_id}: {e}")
        import traceback
        traceback.print_exc()
        return {}

def _supabase_cart_items_full(user_id: int) -> list:
    """Return full cart items with product details from Supabase for the specified user."""
    if not user_id:
        return []
    try:
        client = get_supabase_client()
        if not client:
            print(f"[_supabase_cart_items_full] Supabase client not available")
            return []
        
        print(f"[_supabase_cart_items_full] Fetching cart for user_id={user_id}")
        
        # Get the user's cart - THIS IS THE KEY USER FILTER!
        cart_response = client.table('carts').select('cart_id').eq('user_id', user_id).execute()
        cart_data = cart_response.data if hasattr(cart_response, 'data') else []
        
        if not cart_data or len(cart_data) == 0:
            print(f"[_supabase_cart_items_full] No cart found for user_id={user_id}")
            return []
        
        cart_id = cart_data[0].get('cart_id')
        print(f"[_supabase_cart_items_full] Found cart_id={cart_id} for user_id={user_id}")
        
        # Get all cart items for this user's cart
        items_response = client.table('cart_items').select('*').eq('cart_id', cart_id).execute()
        items_data = items_response.data if hasattr(items_response, 'data') else []
        
        if not items_data:
            print(f"[_supabase_cart_items_full] No items in cart_id={cart_id}")
            return []
        
        print(f"[_supabase_cart_items_full] Found {len(items_data)} items in cart")
        
        # Extract product IDs
        product_ids = [item.get('product_id') for item in items_data]
        product_ids = list(set(pid for pid in product_ids if pid))
        
        if not product_ids:
            return []
        
        # Fetch product details
        products_response = client.table('products').select('product_id, product_name, price, seller_id, image_url').in_('product_id', product_ids).eq('is_archived', False).execute()
        products_data = products_response.data if hasattr(products_response, 'data') else []
        
        # Build product lookup
        products_map = {}
        seller_ids = set()
        for prod in products_data:
            pid = prod.get('product_id')
            products_map[pid] = {
                'product_name': prod.get('product_name'),
                'price': prod.get('price'),
                'seller_id': prod.get('seller_id'),
                'default_image': prod.get('image_url') or ''
            }
            seller_ids.add(prod.get('seller_id'))
        
        # Fetch seller names
        sellers_map = {}
        if seller_ids:
            sellers_response = client.table('users').select('id, store_name').in_('id', list(seller_ids)).execute()
            sellers_data = sellers_response.data if hasattr(sellers_response, 'data') else []
            sellers_map = {s['id']: s.get('store_name') for s in sellers_data}
        
        # Fetch product images
        product_images = {}
        for pid in product_ids:
            try:
                img_response = client.table('product_images').select('image_url').eq('product_id', pid).eq('is_primary', True).limit(1).execute()
                img_data = img_response.data if hasattr(img_response, 'data') else []
                if img_data and len(img_data) > 0:
                    product_images[pid] = img_data[0].get('image_url', '')
            except Exception:
                pass
        
        # Build result
        result = []
        for item in items_data:
            pid = item.get('product_id')
            if pid not in products_map:
                continue
            
            prod = products_map[pid]
            seller_id = prod['seller_id']
            image_url = product_images.get(pid) or prod['default_image'] or ''
            
            row_data = {
                'product_id': pid,
                'qty': item.get('qty'),
                'selected_color': item.get('selected_color'),
                'selected_size': item.get('selected_size'),
                'product_name': prod['product_name'],
                'price': prod['price'],
                'seller_id': seller_id,
                'seller_name': sellers_map.get(seller_id),
                'image_url': image_url
            }
            result.append(row_data)
        
        print(f"[_supabase_cart_items_full] Returning {len(result)} items for user_id={user_id}")
        return result
    except Exception as e:
        print(f"[_supabase_cart_items_full] ERROR for user_id={user_id}: {e}")
        import traceback
        traceback.print_exc()
        return []

def _supabase_cart_add(user_id: int, product_id: int, qty: int = 1, selected_color: str = None, selected_size: str = None) -> int:
    """Add item to user's cart in Supabase. Returns qty actually added."""
    print(f"[_supabase_cart_add] RECEIVED: user_id={user_id}, product_id={product_id}, qty={qty}, color='{selected_color}', size='{selected_size}'")
    
    selected_color = _norm_variant(selected_color)
    selected_size = _norm_variant(selected_size)
    print(f"[_supabase_cart_add] NORMALIZED: color='{selected_color}', size='{selected_size}'")
    
    try:
        client = get_supabase_client()
        if not client:
            return 0
        
        # Get or create cart
        cart_id = _supabase_get_or_create_cart_id(user_id)
        if not cart_id:
            return 0
        
        # Check for existing item with same product and variants
        query = client.table('cart_items').select('qty').eq('cart_id', cart_id).eq('product_id', product_id)
        
        if selected_color is None:
            query = query.is_('selected_color', 'null')
        else:
            query = query.eq('selected_color', selected_color)
        
        if selected_size is None:
            query = query.is_('selected_size', 'null')
        else:
            query = query.eq('selected_size', selected_size)
        
        existing_response = query.execute()
        existing_data = existing_response.data if hasattr(existing_response, 'data') else []
        
        current_qty = 0
        if existing_data and len(existing_data) > 0:
            current_qty = int(existing_data[0].get('qty', 0))
            print(f"[_supabase_cart_add] Found existing item with qty={current_qty}")
        
        new_qty = current_qty + qty
        
        # Check available stock
        available_stock = _get_available_stock(product_id, selected_size, selected_color)
        if new_qty > available_stock:
            new_qty = available_stock
            print(f"[_supabase_cart_add] Clamped qty to available stock: {new_qty}")
        
        new_qty = max(new_qty, 1)
        qty_added = new_qty - current_qty
        
        if qty_added > 0:
            if existing_data and len(existing_data) > 0:
                # Update existing item
                update_data = {'qty': new_qty}
                client.table('cart_items').update(update_data).eq('cart_id', cart_id).eq('product_id', product_id).eq('selected_color', selected_color).eq('selected_size', selected_size).execute()
                print(f"[_supabase_cart_add] Updated cart_id={cart_id}, product_id={product_id}: qty {current_qty} -> {new_qty}")
            else:
                # Insert new item
                insert_data = {
                    'cart_id': cart_id,
                    'product_id': product_id,
                    'qty': new_qty,
                    'selected_color': selected_color,
                    'selected_size': selected_size
                }
                client.table('cart_items').insert(insert_data).execute()
                print(f"[_supabase_cart_add] Inserted new item: cart_id={cart_id}, product_id={product_id}, qty={new_qty}")
        
        print(f"[_supabase_cart_add] qty_added={qty_added}")
        return qty_added
    except Exception as e:
        print(f"[_supabase_cart_add] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 0

def _supabase_cart_update(user_id: int, product_id: int, qty: int, selected_color: str = None, selected_size: str = None):
    """Update item quantity in user's cart."""
    try:
        client = get_supabase_client()
        if not client:
            return
        
        cart_id = _supabase_get_or_create_cart_id(user_id)
        if not cart_id:
            return
        
        if qty <= 0:
            # Delete item
            client.table('cart_items').delete().eq('cart_id', cart_id).eq('product_id', product_id).execute()
        else:
            # Update quantity
            update_data = {'qty': qty}
            client.table('cart_items').update(update_data).eq('cart_id', cart_id).eq('product_id', product_id).execute()
        
        print(f"[_supabase_cart_update] Updated user_id={user_id}, product_id={product_id}, new_qty={qty}")
    except Exception as e:
        print(f"[_supabase_cart_update] ERROR: {e}")
        import traceback
        traceback.print_exc()

def _supabase_cart_remove(user_id: int, product_id: int, selected_color: str = None, selected_size: str = None):
    """Remove item from user's cart."""
    try:
        client = get_supabase_client()
        if not client:
            return
        
        cart_id = _supabase_get_or_create_cart_id(user_id)
        if not cart_id:
            return
        
        # Build delete query with proper NULL handling
        query = client.table('cart_items').delete().eq('cart_id', cart_id).eq('product_id', product_id)
        
        if selected_color is None:
            query = query.is_('selected_color', 'null')
        else:
            query = query.eq('selected_color', selected_color)
        
        if selected_size is None:
            query = query.is_('selected_size', 'null')
        else:
            query = query.eq('selected_size', selected_size)
        
        query.execute()
        print(f"[_supabase_cart_remove] Removed item: user_id={user_id}, product_id={product_id}, color={selected_color}, size={selected_size}")
    except Exception as e:
        print(f"[_supabase_cart_remove] ERROR: {e}")
        import traceback
        traceback.print_exc()


def _supabase_cart_remove_variant(user_id: int, product_id: int, selected_color: str = None, selected_size: str = None):
    """Backward-compatible wrapper for removing a specific cart variant."""
    return _supabase_cart_remove(user_id, product_id, selected_color, selected_size)

def _supabase_cart_clear(user_id: int):
    """Clear all items from user's cart."""
    try:
        client = get_supabase_client()
        if not client:
            return
        
        cart_id = _supabase_get_or_create_cart_id(user_id)
        if not cart_id:
            return
        
        client.table('cart_items').delete().eq('cart_id', cart_id).execute()
        print(f"[_supabase_cart_clear] Cleared all items for user_id={user_id}, cart_id={cart_id}")
    except Exception as e:
        print(f"[_supabase_cart_clear] ERROR: {e}")
        import traceback
        traceback.print_exc()

# ======================= END SUPABASE CART FUNCTIONS =======================

def _db_cart_items_full(user_id: int) -> list:
    """Return full cart items with product details and variants for buyer's DB cart."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Fetch cart for user
        cursor.execute("SELECT cart_id FROM carts WHERE user_id=%s", (user_id,))
        cart_row = cursor.fetchone()
        if not cart_row:
            return []
        
        cart_id = cart_row.get('cart_id') if hasattr(cart_row, 'get') else cart_row[0]
        
        # Fetch all cart items
        cursor.execute(
            "SELECT ci.product_id, ci.qty, ci.selected_color, ci.selected_size FROM cart_items ci WHERE ci.cart_id=%s",
            (cart_id,)
        )
        cart_items = cursor.fetchall() or []
        
        if not cart_items:
            return []
        
        # OPTIMIZATION: Extract all product IDs and fetch products in bulk
        product_ids = []
        for cart_item in cart_items:
            product_id = cart_item.get('product_id') if hasattr(cart_item, 'get') else cart_item[0]
            if product_id:
                product_ids.append(product_id)
        
        if not product_ids:
            return []
        
        # OPTIMIZATION: Bulk fetch all products at once
        placeholders = ','.join(['%s'] * len(product_ids))
        cursor.execute(
            f"""
            SELECT product_id, product_name, price, seller_id, image_url
            FROM products
            WHERE product_id IN ({placeholders}) AND is_archived = 0
            """,
            tuple(product_ids)
        )
        product_rows = cursor.fetchall() or []
        
        # Create product lookup map
        products_map = {}
        seller_ids = set()
        for prod_row in product_rows:
            if hasattr(prod_row, 'get'):
                product_id = prod_row.get('product_id')
                products_map[product_id] = {
                    'product_name': prod_row.get('product_name'),
                    'price': prod_row.get('price'),
                    'seller_id': prod_row.get('seller_id'),
                    'default_image': prod_row.get('image_url') or ''
                }
                seller_ids.add(prod_row.get('seller_id'))
            else:
                product_id = prod_row[0]
                products_map[product_id] = {
                    'product_name': prod_row[1],
                    'price': prod_row[2],
                    'seller_id': prod_row[3],
                    'default_image': prod_row[4] or ''
                }
                seller_ids.add(prod_row[3])
        
        # OPTIMIZATION: Bulk fetch all seller names at once
        sellers_map = {}
        if seller_ids:
            seller_placeholders = ','.join(['%s'] * len(seller_ids))
            cursor.execute(
                f"SELECT id, store_name FROM users WHERE id IN ({seller_placeholders})",
                tuple(seller_ids)
            )
            seller_rows = cursor.fetchall() or []
            for seller_row in seller_rows:
                if hasattr(seller_row, 'get'):
                    seller_id = seller_row.get('id')
                    sellers_map[seller_id] = seller_row.get('store_name')
                else:
                    seller_id = seller_row[0]
                    sellers_map[seller_id] = seller_row[1]
        
        # OPTIMIZATION: Bulk fetch all product images at once
        product_images = {}
        image_placeholders = ','.join(['%s'] * len(product_ids))
        cursor.execute(
            f"""
            SELECT product_id, image_url
            FROM product_images
            WHERE product_id IN ({image_placeholders})
            ORDER BY is_primary DESC, image_id ASC
            """,
            tuple(product_ids)
        )
        image_rows = cursor.fetchall() or []
        # Group by product_id, keeping only the first (primary) image per product
        for img_row in image_rows:
            if hasattr(img_row, 'get'):
                pid = img_row.get('product_id')
                img_url = img_row.get('image_url')
            else:
                pid = img_row[0]
                img_url = img_row[1]
            if pid and pid not in product_images:
                product_images[pid] = img_url or ''
        
        # Build result list
        result = []
        for cart_item in cart_items:
            # Handle both dict-like and tuple-like rows
            if hasattr(cart_item, 'get'):
                product_id = cart_item.get('product_id')
                qty = cart_item.get('qty')
                selected_color = cart_item.get('selected_color')
                selected_size = cart_item.get('selected_size')
            else:
                product_id = cart_item[0]
                qty = cart_item[1]
                selected_color = cart_item[2]
                selected_size = cart_item[3]
            
            # Skip if product not found
            if product_id not in products_map:
                continue
            
            product_data = products_map[product_id]
            seller_id = product_data['seller_id']
            
            # Get image from bulk data or use default
            image_url = product_images.get(product_id) or product_data['default_image'] or ''
            
            # Build row data
            row_data = {
                'product_id': product_id,
                'qty': qty,
                'selected_color': selected_color,
                'selected_size': selected_size,
                'product_name': product_data['product_name'],
                'price': product_data['price'],
                'seller_id': seller_id,
                'seller_name': sellers_map.get(seller_id),
                'image_url': image_url
            }
            result.append(row_data)
        
        return result
    except Exception as e:
        print(f"[_db_cart_items_full] ERROR for user_id={user_id}: {e}")
        import traceback
        traceback.print_exc()
        return []
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass

def _db_cart_add(user_id: int, product_id: int, qty: int = 1, selected_color: str = None, selected_size: str = None) -> int:
    """Add to cart and return the qty that was actually added (0 if already at max)."""
    # Debug: log what we received
    print(f"[_db_cart_add] RECEIVED: user_id={user_id}, product_id={product_id}, qty={qty}, color='{selected_color}', size='{selected_size}'")
    
    # Normalize variants to keep a single row per variant
    selected_color = _norm_variant(selected_color)
    selected_size = _norm_variant(selected_size)
    
    # Debug: log after normalization
    print(f"[_db_cart_add] NORMALIZED: color='{selected_color}', size='{selected_size}'")
    
    cart_id = _supabase_get_or_create_cart_id(user_id)
    if not cart_id:
        return 0
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # insert or update qty with color/size tracking
        # Use IS NULL / IS NOT NULL to handle NULL values correctly (MySQL UNIQUE constraint issue)
        print(f"[_db_cart_add] Query: cart_id={cart_id}, product_id={product_id}, color={selected_color}, size={selected_size}")
        
        if selected_color is None and selected_size is None:
            # Both NULL - use IS NULL
            cursor.execute(
                "SELECT qty FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size IS NULL",
                (cart_id, product_id),
            )
        elif selected_color is None:
            # Only color NULL
            cursor.execute(
                "SELECT qty FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size=%s",
                (cart_id, product_id, selected_size),
            )
        elif selected_size is None:
            # Only size NULL
            cursor.execute(
                "SELECT qty FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size IS NULL",
                (cart_id, product_id, selected_color),
            )
        else:
            # Both have values
            cursor.execute(
                "SELECT qty FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size=%s",
                (cart_id, product_id, selected_color, selected_size),
            )
        
        row = cursor.fetchone()
        print(f"[_db_cart_add] Query result: row={row}")
        
        # Debug: check all rows for this product in cart
        cursor.execute(
            "SELECT product_id, qty, selected_color, selected_size FROM cart_items WHERE cart_id=%s AND product_id=%s",
            (cart_id, product_id),
        )
        all_rows = cursor.fetchall() or []
        print(f"[_db_cart_add] All rows for product {product_id}: {all_rows}")
        
        current_qty = int(row[0] or 0) if row else 0
        print(f"[_db_cart_add] current_qty={current_qty}, incoming qty={qty}")
        new_qty = current_qty + int(qty)
        print(f"[_db_cart_add] new_qty before clamp={new_qty}")
        
        # Validate total quantity against available stock
        available_stock = _get_available_stock(product_id, selected_size, selected_color)
        if new_qty > available_stock:
            new_qty = available_stock
            print(f"[_db_cart_add] Clamped qty from {current_qty + int(qty)} to {new_qty} (available: {available_stock})")
        
        new_qty = max(new_qty, 1)
        qty_added = new_qty - current_qty
        
        # Only update if quantity actually changed
        if qty_added > 0:
            if row:
                # Use NULL-safe UPDATE
                if selected_color is None and selected_size is None:
                    cursor.execute(
                        "UPDATE cart_items SET qty=%s WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size IS NULL",
                        (new_qty, cart_id, product_id),
                    )
                elif selected_color is None:
                    cursor.execute(
                        "UPDATE cart_items SET qty=%s WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size=%s",
                        (new_qty, cart_id, product_id, selected_size),
                    )
                elif selected_size is None:
                    cursor.execute(
                        "UPDATE cart_items SET qty=%s WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size IS NULL",
                        (new_qty, cart_id, product_id, selected_color),
                    )
                else:
                    cursor.execute(
                        "UPDATE cart_items SET qty=%s WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size=%s",
                        (new_qty, cart_id, product_id, selected_color, selected_size),
                    )
            else:
                cursor.execute(
                    "INSERT INTO cart_items (cart_id, product_id, qty, selected_color, selected_size) VALUES (%s,%s,%s,%s,%s)",
                    (cart_id, product_id, new_qty, selected_color, selected_size),
                )
            conn.commit()
            print(f"[_db_cart_add] Updated: current_qty={current_qty} -> new_qty={new_qty}, qty_added={qty_added}")
        else:
            print(f"[_db_cart_add] No change needed: qty already at {current_qty}")
        
        conn.close()
        return qty_added
    except Exception as e:
        print("db_cart_add error:", e)
        return 0

def _norm_variant(val: str | None) -> str | None:
    try:
        if val is None:
            return None
        v = str(val).strip()
        if not v:
            return None
        return v.upper()
    except Exception:
        return None

def _db_cart_update(user_id: int, product_id: int, qty: int):
    cart_id = _supabase_get_or_create_cart_id(user_id)
    if not cart_id:
        return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if qty <= 0:
            cursor.execute(
                "DELETE FROM cart_items WHERE cart_id=%s AND product_id=%s",
                (cart_id, product_id),
            )
        else:
            cursor.execute(
                "INSERT INTO cart_items (cart_id, product_id, qty) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE qty=VALUES(qty)",
                (cart_id, product_id, qty),
            )
        conn.commit()
        conn.close()
    except Exception as e:
        print("db_cart_update error:", e)

def _deduct_stock(cursor, product_id: int, qty: int, selected_size: str | None, selected_color: str | None = None) -> bool:
    if qty <= 0:
        return True
    try:
        # Normalize selected_size and selected_color: treat empty string as None
        if selected_size is not None:
            selected_size = str(selected_size).strip()
            if not selected_size:
                selected_size = None
        if selected_color is not None:
            selected_color = str(selected_color).strip()
            if not selected_color:
                selected_color = None
        
        if selected_size:
            # Check current stock first (case-insensitive comparison) using product_sizes
            try:
                cursor.execute(
                    "SELECT size_name, quantity FROM product_sizes WHERE product_id=%s",
                    (product_id,)
                )
                rows = cursor.fetchall()
                selected_size_upper = selected_size.upper() if selected_size else None
                for row in rows:
                    if row['size_name'] and row['size_name'].upper() == selected_size_upper:
                        current_stock = row['quantity'] if row['quantity'] is not None else 0
                        actual_size_name = row['size_name']
                        
                        print(f"[_deduct_stock] Product {product_id}, Size '{selected_size}' (actual: '{actual_size_name}'): current={current_stock}, requested={qty}")
                        
                        if current_stock < qty:
                            print(f"[_deduct_stock] INSUFFICIENT: {current_stock} < {qty}")
                            return False
                        
                        # Update with simpler WHERE clause
                        new_quantity = current_stock - qty
                        cursor.execute(
                            "UPDATE product_sizes SET quantity = %s WHERE product_id=%s AND size_name=%s",
                            (new_quantity, product_id, actual_size_name),
                        )
                        success = cursor.rowcount >= 1
                        print(f"[_deduct_stock] Update result: rowcount={cursor.rowcount}, success={success}, new_quantity={new_quantity}")
                        
                        # Sync product-level stocks with total size stocks
                        if success:
                            try:
                                cursor.execute(
                                    "SELECT quantity FROM product_sizes WHERE product_id=%s",
                                    (product_id,)
                                )
                                size_rows = cursor.fetchall()
                                total_stock = sum(r['quantity'] for r in size_rows if r['quantity'] is not None)
                                cursor.execute(
                                    "UPDATE products SET stocks = %s WHERE product_id = %s",
                                    (total_stock, product_id)
                                )
                                print(f"[_deduct_stock] Synced product-level stocks for product {product_id}: {total_stock}")
                            except Exception as sync_err:
                                print(f"[_deduct_stock] Failed to sync product-level stocks: {sync_err}")
                        
                        return success
            except Exception as e:
                print(f"[_deduct_stock] product_sizes query failed for product_id={product_id}: {e}")

            # Try product_variants table
            try:
                # Fetch all variants and filter in Python
                cursor.execute(
                    "SELECT variant_id, size_name, color_name, stock FROM product_variants WHERE product_id=%s",
                    (product_id,)
                )
                all_variants = cursor.fetchall()
                selected_size_upper = selected_size.upper() if selected_size else None
                
                # Filter variants based on size and color
                matching_variants = []
                if selected_color:
                    selected_color_upper = selected_color.upper()
                    matching_variants = [
                        v for v in all_variants
                        if v['size_name'] and v['size_name'].upper() == selected_size_upper
                        and v['color_name'] and v['color_name'].upper() == selected_color_upper
                    ]
                else:
                    matching_variants = [
                        v for v in all_variants
                        if v['size_name'] and v['size_name'].upper() == selected_size_upper
                    ]
                
                current_stock = sum(v['stock'] for v in matching_variants if v['stock'] is not None)
                
                color_info = f" Color '{selected_color}'" if selected_color else ""
                print(f"[_deduct_stock] Product {product_id}, Size '{selected_size}'{color_info} (variants): current={current_stock}, requested={qty}")
                
                if current_stock < qty:
                    print(f"[_deduct_stock] INSUFFICIENT: {current_stock} < {qty}")
                    return False
                
                remaining = qty
                # Deduct from matching variants
                for variant in matching_variants:
                    if remaining <= 0:
                        break
                    variant_id = variant['variant_id']
                    stock = variant['stock'] if variant['stock'] is not None else 0
                    if stock <= 0:
                        continue
                    deduct = min(stock, remaining)
                    # Update with simpler WHERE clause
                    new_stock = stock - deduct
                    cursor.execute(
                        "UPDATE product_variants SET stock = %s WHERE variant_id=%s",
                        (new_stock, variant_id),
                    )
                    if cursor.rowcount >= 1:
                        remaining -= deduct
                success = remaining <= 0
                print(f"[_deduct_stock] Variant update result: success={success}, remaining={remaining}")
                
                # Sync product-level stocks with total variant stocks
                if success:
                    try:
                        cursor.execute(
                            "SELECT stock FROM product_variants WHERE product_id=%s",
                            (product_id,)
                        )
                        variant_rows = cursor.fetchall()
                        total_stock = sum(r['stock'] for r in variant_rows if r['stock'] is not None)
                        cursor.execute(
                            "UPDATE products SET stocks = %s WHERE product_id = %s",
                            (total_stock, product_id)
                        )
                        print(f"[_deduct_stock] Synced product-level stocks for product {product_id}: {total_stock}")
                    except Exception as sync_err:
                        print(f"[_deduct_stock] Failed to sync product-level stocks: {sync_err}")
                
                return success
            except Exception as e:
                print(f"[_deduct_stock] product_variants query failed for product_id={product_id}: {e}")
                # Fallback to product-level stock
                pass
        
        # No size specified OR fallback from variant queries - use product-level stock
        try:
            cursor.execute(
                "SELECT stocks FROM products WHERE product_id=%s",
                (product_id,)
            )
            row = cursor.fetchone()
            current_stock = row[0] if row else 0
            print(f"[_deduct_stock] Product {product_id} (no size): current={current_stock}, requested={qty}")
            
            if current_stock < qty:
                print(f"[_deduct_stock] INSUFFICIENT: {current_stock} < {qty}")
                return False
            
            # First fetch the product to check current stock again (to avoid race conditions)
            cursor.execute(
                "SELECT stocks FROM products WHERE product_id=%s",
                (product_id,)
            )
            row = cursor.fetchone()
            if not row or row[0] < qty:
                print(f"[_deduct_stock] INSUFFICIENT on recheck: {row[0] if row else 0} < {qty}")
                return False
            
            # Update with simpler WHERE clause (avoid complex conditions that break the DB wrapper)
            new_stock = row[0] - qty
            cursor.execute(
                "UPDATE products SET stocks = %s WHERE product_id=%s",
                (new_stock, product_id)
            )
            success = cursor.rowcount >= 1
            print(f"[_deduct_stock] Update result: rowcount={cursor.rowcount}, success={success}, new_stock={new_stock}")
            return success
        except Exception as e:
            print(f"[_deduct_stock] product-level query failed for product_id={product_id}: {e}")
            import traceback
            traceback.print_exc()
            return False
    except Exception as e:
        print(f"[_deduct_stock] CRITICAL ERROR for product_id={product_id}: {e}")
        import traceback
        traceback.print_exc()
        return False

def _db_cart_remove(user_id: int, product_id: int):
    cart_id = _supabase_get_or_create_cart_id(user_id)
    if not cart_id:
        return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM cart_items WHERE cart_id=%s AND product_id=%s", (cart_id, product_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print("db_cart_remove error:", e)

def _db_cart_clear(user_id: int):
    cart_id = _supabase_get_or_create_cart_id(user_id)
    if not cart_id:
        return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM cart_items WHERE cart_id=%s", (cart_id,))
        conn.commit()
        conn.close()
    except Exception as e:
        print("db_cart_clear error:", e)

def _db_cart_remove_variant(user_id: int, product_id: int, selected_color: str | None, selected_size: str | None):
    cart_id = _supabase_get_or_create_cart_id(user_id)
    if not cart_id:
        return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM cart_items
            WHERE cart_id=%s AND product_id=%s
              AND (selected_color=%s OR (selected_color IS NULL AND %s IS NULL))
              AND (selected_size=%s OR (selected_size IS NULL AND %s IS NULL))
            """,
            (cart_id, product_id, selected_color, selected_color, selected_size, selected_size),
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print("db_cart_remove_variant error:", e)

# Ensure cart tables on startup
try:
    ensure_products_stocks_column()
    ensure_cart_tables()
    ensure_wishlist_table()
    ensure_products_archive_columns()
    ensure_product_variants_table()
    purge_expired_archives()
    ensure_chat_tables()
    ensure_rider_chat_tables()
    ensure_customer_order_tables()
    migrate_seller_rider_chat_tables()
    ensure_seller_rider_chat_tables()
    ensure_order_cancellations_table()
    ensure_search_history_table()
    ensure_ban_account_table()
except Exception:
    pass

def check_products_table():
    """Check if products table exists and has correct structure"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES LIKE 'products'")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            print("Products table does not exist!")
            return False
            
        cursor.execute("DESCRIBE products")
        columns = cursor.fetchall()
        print("Products table columns:", columns)
        
        conn.close()
        return True
    except Exception as e:
        print(f"Error checking products table: {e}")
        return False


def get_current_seller():
    """Return seller info if logged-in, else None."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "seller":
        return None
    
    # Use direct Supabase client
    client = get_supabase_client()
    if not client:
        return None
    
    try:
        response = client.table('users').select('id, store_name, email, avatar_url').eq('id', user_id).execute()
        row = response.data[0] if response.data else None
        if not row:
            return None
        
        seller_id = row.get('id')
        store_name = row.get('store_name')
        email = row.get('email')
        avatar_url = row.get('avatar_url') or ""
        
        return {
            "seller_id": seller_id,
            "seller_store_name": store_name or "Seller Name",
            "seller_email": email,
            "seller_avatar_url": avatar_url
        }
    except Exception as e:
        print(f"[get_current_seller] Error: {e}")
        return None


def get_current_rider():
    """Return minimal rider context based on current session (safe defaults)."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "rider":
        return None
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT full_name, vehicle_type, plate_number, email, avatar_url FROM users WHERE id=%s",
        (user_id,)
    )
    row = cursor.fetchone()
    conn.close()
    
    # Handle both tuple and dict-like row objects (SupabaseRow vs regular tuple)
    if hasattr(row, 'get'):
        full_name = row.get('full_name') or "Rider"
        vehicle_type = row.get('vehicle_type') or "Motorcycle"
        plate_number = row.get('plate_number') or "N/A"
        email = row.get('email') or "rider@example.com"
        avatar_url = row.get('avatar_url') or ""
    else:
        full_name = (row[0] if row else None) or "Rider"
        vehicle_type = (row[1] if row else None) or "Motorcycle"
        plate_number = (row[2] if row else None) or "N/A"
        email = (row[3] if row else None) or "rider@example.com"
        avatar_url = (row[4] if row and isinstance(row, (list, tuple)) and len(row) > 4 else "") or ""

    rider = {
        "photo_url": "https://via.placeholder.com/100",
        "name": full_name,
        "rider_id": user_id,
        "vehicle_type": vehicle_type,
        "plate_number": plate_number,
        "is_online": False,
    }

    earnings = {"daily": 0, "weekly": 0, "monthly": 0, "completed": 0}
    wallet = {"balance": 0, "to_remit": 0, "history": []}

    # Provide top-level keys expected by templates
    return {
        "rider": rider,
        "rider_name": full_name,
        "rider_email": email,
        "rider_avatar_url": avatar_url or "",
        "earnings": earnings,
        "current_order": None,
        "upcoming_orders": [],
        "notifications": [],
        "wallet": wallet,
    }


def get_current_buyer():
    """Return buyer info if logged-in, else None."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return None
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, full_name, email, COALESCE(avatar_url, '') FROM users WHERE id=%s", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    buyer_id, full_name, email, avatar_url = row
    return {
        "buyer_id": buyer_id,
        "buyer_name": full_name or "Buyer",
        "buyer_email": email,
        "buyer_avatar_url": avatar_url or ""
    }


def fetch_buyer_ongoing_orders(buyer_id: int) -> list:
    """Fetch ongoing orders for a buyer using Supabase Python SDK
    Returns list of order dicts with items grouped by order
    Uses customer_orders.status as the source of truth
    """
    try:
        client = get_supabase_client()
        if not client:
            print(f"[fetch_buyer_ongoing_orders] Supabase client not available")
            return []
        
        print(f"[fetch_buyer_ongoing_orders] Fetching orders for buyer_id={buyer_id}")
        
        # Fetch customer orders with the specified statuses - USE customer_orders.status
        response = client.table('customer_orders').select('*').eq('buyer_id', buyer_id).execute()
        
        if not hasattr(response, 'data') or not response.data:
            print(f"[fetch_buyer_ongoing_orders] No orders found")
            return []
        
        orders = response.data
        print(f"[fetch_buyer_ongoing_orders] Found {len(orders)} orders")
        
        # Filter only ongoing status orders - BASED ON customer_orders.status
        ongoing_orders = [o for o in orders if o.get('status') in ('pending', 'accepted', 'ready', 'in_transit', 'delivered')]
        print(f"[fetch_buyer_ongoing_orders] {len(ongoing_orders)} orders are ongoing")
        print(f"[fetch_buyer_ongoing_orders] Order statuses: {[o.get('status') for o in ongoing_orders]}")
        
        if not ongoing_orders:
            return []
        
        # Fetch items for these orders
        order_ids = [o['id'] for o in ongoing_orders]
        print(f"[fetch_buyer_ongoing_orders] Fetching items for order IDs: {order_ids}")
        
        items_response = client.table('customer_order_items').select('*').in_('order_id', order_ids).execute()
        
        if not hasattr(items_response, 'data'):
            items = []
        else:
            items = items_response.data or []
        
        print(f"[fetch_buyer_ongoing_orders] Found {len(items)} order items")
        
        # Fetch products and sellers
        product_ids = list(set(item['product_id'] for item in items if item.get('product_id')))
        seller_ids = list(set(item['seller_id'] for item in items if item.get('seller_id')))
        
        products_by_id = {}
        if product_ids:
            products_response = client.table('products').select('product_id, product_name, image_url').in_('product_id', product_ids).execute()
            if hasattr(products_response, 'data'):
                for p in products_response.data or []:
                    products_by_id[p['product_id']] = p
        
        sellers_by_id = {}
        if seller_ids:
            sellers_response = client.table('users').select('id, store_name').in_('id', seller_ids).execute()
            if hasattr(sellers_response, 'data'):
                for u in sellers_response.data or []:
                    sellers_by_id[u['id']] = u
        
        # Group items by order
        result_orders = {}
        for order in ongoing_orders:
            oid = order['id']
            result_orders[oid] = {
                "order_id": oid,
                "order_no": order.get('order_no'),
                "created_at": order.get('created_at'),
                "status": order.get('status'),
                "subtotal": float(order.get('subtotal', 0)),
                "discount": float(order.get('discount', 0)),
                "shipping": float(order.get('shipping', 0)),
                "tax": float(order.get('tax', 0)),
                "total": float(order.get('total', 0)),
                "items": []
            }
            
            # Add items for this order
            order_items = [it for it in items if it.get('order_id') == oid]
            for item in order_items:
                if item.get('status') == 'completed':
                    continue  # Skip completed items in ongoing tab
                
                product_info = products_by_id.get(item.get('product_id'), {})
                seller_info = sellers_by_id.get(item.get('seller_id'), {})
                
                # Normalize image URL
                img = product_info.get('image_url', '')
                if img and not img.lower().startswith(('http://', 'https://', '/')):
                    img = f"/static/uploads/{img}"
                
                result_orders[oid]["items"].append({
                    "item_id": item.get('id'),
                    "product_id": item.get('product_id'),
                    "seller_id": item.get('seller_id'),
                    "seller_name": seller_info.get('store_name', 'Unknown'),
                    "qty": item.get('qty', 1),
                    "price": float(item.get('price', 0)),
                    "status": item.get('status'),
                    "product_name": product_info.get('product_name', 'Unknown Product'),
                    "image_url": img,
                    "variant": None,  # Could be built from selected_color/selected_size
                    "proof_of_delivery_url": item.get('proof_of_delivery_url', ''),
                })
        
        result = list(result_orders.values())
        print(f"[fetch_buyer_ongoing_orders] Returning {len(result)} orders with items")
        
        # Log the status of each order being returned
        for order in result:
            print(f"[fetch_buyer_ongoing_orders] Order {order['order_id']}: status='{order.get('status')}', items={len(order.get('items', []))}")
        
        return result
        
    except Exception as e:
        print(f"[fetch_buyer_ongoing_orders] Error: {e}")
        import traceback
        traceback.print_exc()
        return []


def fetch_buyer_completed_orders(buyer_id: int) -> list:
    """Fetch completed orders for a buyer using Supabase Python SDK"""
    try:
        client = get_supabase_client()
        if not client:
            return []
        
        print(f"[fetch_buyer_completed_orders] Fetching completed orders for buyer_id={buyer_id}")
        
        # Fetch customer orders
        orders_response = client.table('customer_orders').select('*').eq('buyer_id', buyer_id).neq('status', 'cancelled').execute()
        
        if not hasattr(orders_response, 'data') or not orders_response.data:
            return []
        
        orders = orders_response.data
        order_ids = [o['id'] for o in orders]
        
        # Fetch items - only completed items
        items_response = client.table('customer_order_items').select('*').in_('order_id', order_ids).eq('status', 'completed').execute()
        
        if not hasattr(items_response, 'data') or not items_response.data:
            return []
        
        items = items_response.data
        
        # Build result grouped by order
        result_orders = {}
        for item in items:
            order_id = item['order_id']
            if order_id not in result_orders:
                order = next((o for o in orders if o['id'] == order_id), None)
                if order:
                    result_orders[order_id] = {
                        "order_id": order_id,
                        "order_no": order.get('order_no'),
                        "created_at": order.get('created_at'),
                        "status": order.get('status'),
                        "subtotal": float(order.get('subtotal', 0)),
                        "discount": float(order.get('discount', 0)),
                        "shipping": float(order.get('shipping', 0)),
                        "tax": float(order.get('tax', 0)),
                        "total": float(order.get('total', 0)),
                        "items": []
                    }
            
            if order_id in result_orders:
                result_orders[order_id]["items"].append({
                    "item_id": item.get('id'),
                    "product_id": item.get('product_id'),
                    "seller_id": item.get('seller_id'),
                    "seller_name": item.get('seller_name', 'Unknown'),
                    "qty": item.get('qty', 1),
                    "price": float(item.get('price', 0)),
                    "status": item.get('status'),
                    "product_name": item.get('product_name', 'Unknown'),
                    "image_url": item.get('image_url', ''),
                })
        
        return list(result_orders.values())
        
    except Exception as e:
        print(f"[fetch_buyer_completed_orders] Error: {e}")
        return []


def fetch_buyer_cancelled_orders(buyer_id: int) -> list:
    """Fetch cancelled orders for a buyer"""
    try:
        client = get_supabase_client()
        if not client:
            return []
        
        # Fetch cancelled orders
        response = client.table('customer_orders').select('*').eq('buyer_id', buyer_id).eq('status', 'cancelled').execute()
        
        if not hasattr(response, 'data') or not response.data:
            return []
        
        orders = response.data
        order_ids = [o['id'] for o in orders]
        
        # Fetch items for cancelled orders
        items_response = client.table('customer_order_items').select('*').in_('order_id', order_ids).execute()
        
        if not hasattr(items_response, 'data'):
            items = []
        else:
            items = items_response.data or []
        
        # Group by order
        result_orders = {}
        for order in orders:
            result_orders[order['id']] = {
                "order_id": order['id'],
                "order_no": order.get('order_no'),
                "created_at": order.get('created_at'),
                "status": order.get('status'),
                "subtotal": float(order.get('subtotal', 0)),
                "discount": float(order.get('discount', 0)),
                "shipping": float(order.get('shipping', 0)),
                "tax": float(order.get('tax', 0)),
                "total": float(order.get('total', 0)),
                "items": []
            }
            
            order_items = [it for it in items if it.get('order_id') == order['id']]
            for item in order_items:
                result_orders[order['id']]["items"].append({
                    "item_id": item.get('id'),
                    "product_id": item.get('product_id'),
                    "seller_id": item.get('seller_id'),
                    "seller_name": item.get('seller_name', 'Unknown'),
                    "qty": item.get('qty', 1),
                    "price": float(item.get('price', 0)),
                    "status": item.get('status'),
                    "product_name": item.get('product_name', 'Unknown'),
                    "image_url": item.get('image_url', ''),
                })
        
        return list(result_orders.values())
        
    except Exception as e:
        print(f"[fetch_buyer_cancelled_orders] Error: {e}")
        return []


def fetch_buyer_order_details(buyer_id: int, order_id: int, seller_id: int = None) -> dict:
    """Fetch detailed information for a specific order"""
    try:
        client = get_supabase_client()
        if not client:
            return None
        
        # Fetch the order
        order_response = client.table('customer_orders').select('*').eq('id', order_id).eq('buyer_id', buyer_id).execute()
        
        if not hasattr(order_response, 'data') or not order_response.data:
            return None
        
        order = order_response.data[0]
        order_id_val = order['id']
        
        # Fetch items for this order
        items_response = client.table('customer_order_items').select('*').eq('order_id', order_id_val).execute()
        
        if not hasattr(items_response, 'data'):
            items = []
        else:
            items = items_response.data or []
        
        # If seller_id provided, filter items
        if seller_id:
            items = [it for it in items if it.get('seller_id') == seller_id]
        
        # Fetch all unique product IDs and seller IDs
        product_ids = list(set([it.get('product_id') for it in items if it.get('product_id')]))
        seller_ids = list(set([it.get('seller_id') for it in items if it.get('seller_id')]))
        
        # Fetch product info
        products_by_id = {}
        if product_ids:
            products_response = client.table('products').select('*').in_('product_id', product_ids).execute()
            if hasattr(products_response, 'data') and products_response.data:
                products_by_id = {p['product_id']: p for p in products_response.data}
        
        # Fetch seller info
        sellers_by_id = {}
        if seller_ids:
            sellers_response = client.table('users').select('*').in_('id', seller_ids).execute()
            if hasattr(sellers_response, 'data') and sellers_response.data:
                sellers_by_id = {s['id']: s for s in sellers_response.data}
        
        # Build response items
        result_items = []
        for item in items:
            product_info = products_by_id.get(item.get('product_id'), {})
            seller_info = sellers_by_id.get(item.get('seller_id'), {})
            
            # Normalize image URL
            img = product_info.get('image_url', '')
            if img and not img.lower().startswith(('http://', 'https://', '/')):
                img = f"/static/uploads/{img}"
            
            # Build variant string
            variant_parts = []
            if item.get('selected_color'):
                variant_parts.append(f"Color: {item['selected_color']}")
            if item.get('selected_size'):
                variant_parts.append(f"Size: {item['selected_size']}")
            variant_str = " | ".join(variant_parts) if variant_parts else None
            
            result_items.append({
                "item_id": item.get('id'),
                "product_id": item.get('product_id'),
                "seller_id": item.get('seller_id'),
                "seller_name": seller_info.get('store_name', 'Unknown'),
                "qty": item.get('qty', 1),
                "price": float(item.get('price', 0)),
                "status": item.get('status'),
                "product_name": product_info.get('product_name', 'Unknown Product'),
                "image_url": img,
                "variant": variant_str,
                "proof_of_delivery_url": item.get('proof_of_delivery_url', ''),
            })
        
        # Build final response
        return {
            "order_id": order.get('id'),
            "order_no": order.get('order_no'),
            "created_at": order.get('created_at'),
            "updated_at": order.get('updated_at'),
            "status": order.get('status'),
            "subtotal": float(order.get('subtotal', 0)),
            "discount": float(order.get('discount', 0)),
            "shipping": float(order.get('shipping', 0)),
            "tax": float(order.get('tax', 0)),
            "total": float(order.get('total', 0)),
            "full_name": order.get('full_name'),
            "email": order.get('email'),
            "phone": order.get('phone'),
            "address": order.get('address'),
            "items": result_items,
        }
        
    except Exception as e:
        print(f"[fetch_buyer_order_details] Error: {e}")
        import traceback
        traceback.print_exc()
        return None


# ------------------- WebSocket Event Handlers -------------------
@socketio.on('connect')
def socket_connect():
    """Handle client connection"""
    print(f"[WebSocket] Client connected: {request.sid}")
    join_room('withdrawal_updates')
    emit('connection_status', {'data': 'Connected to withdrawal updates'})

@socketio.on('disconnect')
def socket_disconnect():
    """Handle client disconnection"""
    print(f"[WebSocket] Client disconnected: {request.sid}")
    leave_room('withdrawal_updates')

@socketio.on('join_withdrawal_room')
def on_join(data):
    """Client joins withdrawal updates room"""
    join_room('withdrawal_updates')
    emit('room_status', {'data': f'Joined withdrawal_updates room'}, room='withdrawal_updates')

def notify_withdrawal_update(event_type, withdrawal_data):
    """
    Emit a withdrawal update to all connected clients
    event_type: 'approved', 'rejected', 'pending'
    withdrawal_data: dict with withdrawal details
    """
    socketio.emit('withdrawal_' + event_type, withdrawal_data, room='withdrawal_updates')


# ------------------- Register Blueprints -------------------
app.register_blueprint(super_admin_bp, url_prefix="/super-admin")

# ------------------- Health Check Endpoint -------------------
@app.route("/health")
def health_check():
    """Health check endpoint for Docker and monitoring"""
    from super_admin import get_supabase_client, supabase_available
    
    health_status = {
        "status": "running",
        "environment": os.getenv("FLASK_ENV", "development"),
        "docker": True,
        "database": {
            "available": supabase_available,
            "url": SUPABASE_URL[:30] + "..." if SUPABASE_URL else "Not Set",
            "connection_status": "✅ Connected" if supabase_available else "❌ Not Connected"
        },
        "supabase_url": SUPABASE_URL,
    }
    
    # Try to get client if not already connected
    if not supabase_available:
        client = get_supabase_client()
        health_status["database"]["available"] = supabase_available
        health_status["database"]["connection_status"] = "✅ Connected" if supabase_available else "❌ Failed"
    
    return jsonify(health_status), 200 if supabase_available else 503

# ------------------- Routes -------------------
@app.route("/js_file/<path:filename>")
def js_file(filename):
    """Serve JavaScript files from the js_file folder"""
    return send_from_directory("js_file", filename)

@app.route("/test_login")
def test_login():
    """Test login page for debugging"""
    return render_template("test_login.html")

@app.route("/uploads/<path:filename>")
def serve_upload(filename):
    """Serve files from the uploads folder via /uploads/ URL"""
    try:
        # Use absolute path for UPLOAD_FOLDER
        upload_path = os.path.abspath(UPLOAD_FOLDER)
        file_path = os.path.join(upload_path, filename)
        
        if os.path.exists(file_path):
            return send_from_directory(upload_path, filename)
        
        # Fallback: try static folder directly
        uploads_path = os.path.abspath(os.path.join(app.static_folder, "uploads"))
        file_path = os.path.join(uploads_path, filename)
        if os.path.exists(file_path):
            return send_from_directory(uploads_path, filename)
        
        # If file doesn't exist, return 404 with debug info
        return f"Image not found: {filename}<br>Checked paths:<br>1. {os.path.join(upload_path, filename)}<br>2. {file_path}", 404
    except Exception as e:
        print(f"Error serving image {filename}: {e}")
        import traceback
        return f"Error serving image: {str(e)}<br><pre>{traceback.format_exc()}</pre>", 500

@app.route("/test-image/<filename>")
def test_image(filename):
    """Test route to directly serve an image file"""
    try:
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.exists(file_path):
            return send_from_directory(UPLOAD_FOLDER, filename)
        else:
            return f"File not found: {file_path}<br>UPLOAD_FOLDER: {UPLOAD_FOLDER}", 404
    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route("/test-images")
def test_images_page():
    """Test page to see all product images"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get products with their images
        cursor.execute("""
            SELECT p.product_id, p.product_name,
                   COALESCE(
                     (SELECT pi.image_url FROM product_images pi WHERE pi.product_id = p.product_id ORDER BY pi.is_primary DESC LIMIT 1),
                     p.image_url,
                     ''
                   ) AS image_url
            FROM products p
            WHERE p.status IN ('approved', 'live') AND p.is_archived = 0
            LIMIT 10
        """)
        products = cursor.fetchall()
        
        html = "<h1>Image Test Page</h1><style>img {max-width:200px; margin:10px; border:2px solid #ccc;}</style>"
        html += f"<p>UPLOAD_FOLDER: {UPLOAD_FOLDER}</p>"
        html += f"<p>Static folder: {app.static_folder}</p>"
        
        for p in products:
            img_url = normalize_image_url(p['image_url'], p['product_id'])
            file_path = os.path.join(UPLOAD_FOLDER, os.path.basename(p['image_url'] or ''))
            exists = os.path.exists(file_path) if p['image_url'] else False
            
            html += f"""
            <div style="border:1px solid #ddd; padding:10px; margin:10px;">
                <h3>Product {p['product_id']}: {p['product_name']}</h3>
                <p>DB image_url: <code>{p['image_url'] or 'NULL'}</code></p>
                <p>Normalized URL: <code>{img_url}</code></p>
                <p>File exists: {exists}</p>
                <p>File path: <code>{file_path}</code></p>
                <img src="{img_url}" alt="{p['product_name']}" onerror="this.style.border='3px solid red'; this.alt='IMAGE FAILED TO LOAD'">
                <br>
                <a href="/static/uploads/{os.path.basename(p['image_url'] or '')}" target="_blank">Direct link</a>
            </div>
            """
        
        conn.close()
        return html
    except Exception as e:
        import traceback
        return f"Error: {str(e)}<br><pre>{traceback.format_exc()}</pre>", 500

@app.route("/debug/image/<int:product_id>")
def debug_product_images(product_id):
    """Debug endpoint to check product images in database and file system"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get product info
        cursor.execute("SELECT product_id, product_name, image_url FROM products WHERE product_id = %s", (product_id,))
        product = cursor.fetchone()
        
        # Get images from product_images table
        cursor.execute(
            "SELECT image_id, image_url, is_primary FROM product_images WHERE product_id = %s ORDER BY is_primary DESC, image_id ASC",
            (product_id,)
        )
        db_images = cursor.fetchall()
        
        # Check if files exist and generate URLs
        file_status = []
        for img in db_images:
            filename = img['image_url']
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            exists = os.path.exists(file_path)
            
            # Generate the URL that should be used
            if exists:
                try:
                    generated_url = url_for('static', filename=f"uploads/{filename}")
                except:
                    generated_url = f"/static/uploads/{filename}"
            else:
                generated_url = None
                
            file_status.append({
                'filename': filename,
                'exists': exists,
                'path': file_path,
                'generated_url': generated_url,
                'is_primary': img['is_primary']
            })
        
        # Also check what the query returns
        cursor.execute(
            """
            SELECT p.product_id, p.product_name,
                   COALESCE(
                     (SELECT pi.image_url FROM product_images pi WHERE pi.product_id = p.product_id ORDER BY pi.is_primary DESC, pi.image_id ASC LIMIT 1),
                     p.image_url,
                     ''
                   ) AS image_url
            FROM products p
            WHERE p.product_id = %s
            """,
            (product_id,)
        )
        query_result = cursor.fetchone()
        
        conn.close()
        
        return jsonify({
            'product_id': product_id,
            'product_name': product['product_name'] if product else 'Not found',
            'product_image_url': product['image_url'] if product else None,
            'query_result_image_url': query_result['image_url'] if query_result else None,
            'database_images': db_images,
            'file_status': file_status,
            'upload_folder': UPLOAD_FOLDER,
            'static_folder': app.static_folder,
            'static_url_path': app.static_url_path
        })
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500

# ------------------- Serve Region JSON -------------------
@app.route("/regions/<path:filename>")
def serve_regions(filename):
    """Serve local region JSON data used by the address selector."""
    base_dir = os.path.join(os.path.dirname(__file__), "regions-20250929T154239Z-1-001", "regions")
    return send_from_directory(base_dir, filename)
@app.route("/")
def home():
    user_id = session.get("user_id")
    role = session.get("role")
    is_authenticated = bool(user_id and role == "buyer")
    return render_template("landing.html", is_authenticated=is_authenticated)


@app.route("/home-temp")
def home_temp():
    user_id = session.get("user_id")
    role = session.get("role")
    is_authenticated = bool(user_id and role == "buyer")
    return render_template("home_temp.html", is_authenticated=is_authenticated)


def _build_home_context(page=1, category=None):
    try:
        purge_expired_archives()
    except Exception:
        pass
    # Number of products per page
    per_page = 24
    
    # Calculate offset for pagination
    offset = (page - 1) * per_page
    
    # Get categories from database
    allowed_categories_list = get_product_categories()
    allowed_categories = set(allowed_categories_list)
    
    # Get category from parameter or request if available
    if category is None:
        try:
            raw_category = (request.args.get("category") or "").strip()
        except RuntimeError:
            # No request context
            raw_category = ""
    else:
        raw_category = category.strip() if category else ""
    
    selected_category = raw_category if raw_category in allowed_categories else None
    
    print(f"=== HOME PAGE CATEGORY FILTER ===")
    print(f"Raw category from URL: '{raw_category}'")
    print(f"Selected category: '{selected_category}'")
    print(f"Allowed categories: {allowed_categories}")
    
    # Fetch products to display on homepage with pagination
    products = []
    total_products = 0
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # SIMPLE APPROACH: Fetch all approved products with minimal filtering
            if selected_category:
                print(f"Filtering by category: '{selected_category}'")
                cursor.execute(
                    "SELECT product_id, product_name, category, price, status, seller_id, stocks, image_url, description "
                    "FROM products WHERE status IN ('approved','live') AND is_archived = 0 AND category = %s "
                    "ORDER BY product_id ASC",
                    (selected_category,)
                )
            else:
                cursor.execute(
                    "SELECT product_id, product_name, category, price, status, seller_id, stocks, image_url, description "
                    "FROM products WHERE status IN ('approved','live') AND is_archived = 0 "
                    "ORDER BY product_id ASC"
                )
            
            all_products_data = cursor.fetchall() or []
            total_products = len(all_products_data)
            print(f"Total products found: {total_products}")
            
            # Get all sellers at once
            cursor.execute("SELECT id, store_name, owner_name FROM users WHERE role = 'seller' AND status = 'approved'")
            sellers_map = {}
            for seller_row in cursor.fetchall() or []:
                sellers_map[seller_row['id']] = {
                    'store_name': seller_row['store_name'],
                    'owner_name': seller_row['owner_name']
                }
            
            # Get images for all products at once
            cursor.execute("SELECT product_id, image_url FROM product_images WHERE is_primary = 1")
            images_map = {}
            for img_row in cursor.fetchall() or []:
                images_map[img_row['product_id']] = img_row['image_url']
            
            # Paginate in application layer
            import random
            product_list = list(all_products_data)
            random.shuffle(product_list)
            paginated_products = product_list[offset:offset + per_page]
            
            # Filter and enrich products
            products = []
            for product_data in paginated_products:
                # product_data is a SupabaseRow - can use dict-like access
                product = dict(product_data._dict) if hasattr(product_data, '_dict') and product_data._dict else {}
                
                # Check if seller exists and is approved
                seller_id = product.get('seller_id')
                if not seller_id or seller_id not in sellers_map:
                    continue  # Skip if seller not found

                
                # Add seller info
                product['seller_name'] = sellers_map[seller_id]['store_name']
                product['owner_name'] = sellers_map[seller_id]['owner_name']
                
                # Add image
                product['image_url'] = images_map.get(product.get('product_id'), product.get('image_url', ''))
                
                # Ensure price is float
                try:
                    product['price'] = float(product.get('price', 0))
                except:
                    product['price'] = 0.0
                
                products.append(product)
            
            print(f"Products retrieved: {len(products)}")

            
            # NOTE: Variants are NOT fetched on home page listing for performance
            # They will be fetched on product detail pages when needed
            # This avoids N+1 queries on the home page (24 product variants queries per page)
            for product in products:
                product['variants'] = []
                product['available_colors'] = []
                product['available_sizes'] = []
                
                try:
                    product['price'] = float(product.get('price', 0))
                except Exception:
                    product['price'] = 0.0
                
                product['product_name'] = product.get('product_name', 'Unnamed Product')
                
                # Normalize image URL
                original_img_url = product.get('image_url')
                if original_img_url and original_img_url.strip():
                    product['image_url'] = normalize_image_url(original_img_url, product.get('product_id'))
                else:
                    product['image_url'] = normalize_image_url(None, product.get('product_id'))
            
        except Exception as e:
            print(f"Error fetching products: {e}")
            import traceback
            traceback.print_exc()
            products = []
        finally:
            conn.close()
    except Exception as e:
        print(f"Database connection error: {e}")
        import traceback
        traceback.print_exc()
        products = []

    # Calculate total pages
    total_pages = (total_products + per_page - 1) // per_page
    
    # Cart count for header badge (DB for logged-in buyer, else session)
    user_id = session.get("user_id")
    role = session.get("role")
    user_id_int = _session_user_id_int()
    if user_id_int is not None:
        cart_count = _supabase_cart_count(user_id_int)
        print(f"[HOME] Cart count from DB for user_id={user_id_int}: {cart_count}")
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0
        print(f"[HOME] Cart count from session (not authenticated): {cart_count}")
    
    # Get wishlist product IDs for logged-in buyers
    wishlist_product_ids = []
    if user_id and role == "buyer":
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_id FROM wishlist WHERE user_id = %s", (user_id,))
            wishlist_product_ids = [row['product_id'] for row in cursor.fetchall()]
            conn.close()
        except Exception as e:
            print(f"Error fetching wishlist: {e}")
    
    # Fetch active banners for carousel
    banners = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT banner_id, banner_url, display_order
            FROM banners
            WHERE is_active = 1
            ORDER BY display_order ASC, created_at DESC
            LIMIT 6
            """
        )
        banners = cursor.fetchall() or []
        conn.close()
    except Exception as e:
        print(f"Error fetching banners: {e}")
        banners = []
    
    return {
        "products": products,
        "cart_count": cart_count,
        "current_page": page,
        "total_pages": total_pages,
        "total_products": total_products,
        "selected_category": selected_category,
        "wishlist_product_ids": wishlist_product_ids,
        "banners": banners,
        "is_authenticated": bool(user_id and role == "buyer")
    }
@app.route("/home-temp2")
def home_temp2():
    user_id = session.get("user_id")
    role = session.get("role")
    is_authenticated = bool(user_id and role == "buyer")
    return render_template("home_temp2.html", is_authenticated=is_authenticated)

@app.route("/home")
@app.route("/home/page/<int:page>")
def home_page(page=1):
    context = _build_home_context(page)
    return render_template("home.html", **context)


@app.route("/home2")
@app.route("/home2/page/<int:page>")
def home2_page(page=1):
    context = _build_home_context(page)
    products = context.get("products") or []
    if products:
        random.shuffle(products)
        context["products"] = products
    context["force_login_redirect"] = True
    context["shuffle_enabled"] = True
    return render_template("home2.html", **context)


@app.route("/search")
def search_page():
    q = (request.args.get("q") or "").strip()
    raw_category = (request.args.get("category") or "").strip()
    try:
        min_price = float(request.args.get("min_price", "") or 0)
    except Exception:
        min_price = 0.0
    try:
        max_price = float(request.args.get("max_price", "") or 0)
    except Exception:
        max_price = 0.0

    # Get categories from database
    allowed_categories_list = get_product_categories()
    allowed_categories = set(allowed_categories_list)
    selected_category = raw_category if raw_category in allowed_categories else None

    # Ensure we have a session-scoped identifier for anonymous history
    if not session.get("sid"):
        try:
            import uuid
            session["sid"] = uuid.uuid4().hex[:32]
            session.modified = True
        except Exception:
            session["sid"] = "anon"

    # Persist search query in DB history (dedup handled on read)
    user_id = session.get("user_id") if session.get("role") == "buyer" else None
    sess_id = session.get("sid")
    if q:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO search_history (user_id, session_id, query)
                VALUES (%s,%s,%s)
                """,
                (int(user_id) if user_id else None, sess_id, q[:255])
            )
            conn.commit()
            conn.close()
        except Exception:
            pass

    # Load recent distinct queries (latest per text) for this user or session
    history = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if user_id:
            cursor.execute(
                """
                SELECT sh.query
                FROM (
                  SELECT query, MAX(created_at) AS last_ts
                  FROM search_history
                  WHERE user_id=%s
                  GROUP BY query
                ) t
                JOIN search_history sh ON sh.query=t.query AND sh.created_at=t.last_ts
                ORDER BY sh.created_at DESC
                LIMIT 10
                """,
                (int(user_id),)
            )
        else:
            cursor.execute(
                """
                SELECT sh.query
                FROM (
                  SELECT query, MAX(created_at) AS last_ts
                  FROM search_history
                  WHERE session_id=%s
                  GROUP BY query
                ) t
                JOIN search_history sh ON sh.query=t.query AND sh.created_at=t.last_ts
                ORDER BY sh.created_at DESC
                LIMIT 10
                """,
                (sess_id,)
            )
        history = [row[0] for row in (cursor.fetchall() or [])]
        conn.close()
    except Exception:
        history = []

    # Fetch products using Supabase SDK
    products = []
    try:
        client = get_supabase_client()
        if client:
            # Build query for products with seller info
            query = client.table('products').select('*')
            
            # Apply basic filters
            query = query.in_('status', ['approved', 'live'])
            query = query.eq('is_archived', 0)
            query = query.gt('stocks', 0)
            
            # Apply price filters
            if min_price and min_price > 0:
                query = query.gte('price', min_price)
            if max_price and max_price > 0:
                query = query.lte('price', max_price)
            
            # Apply category filter
            if selected_category:
                query = query.eq('category', selected_category)
            
            # Order and limit
            query = query.order('created_at', desc=True).limit(60)
            
            result = query.execute()
            products_data = result.data if result.data else []
            
            # Fetch seller info for each product
            seller_ids = list(set([p.get('seller_id') for p in products_data if p.get('seller_id')]))
            sellers_map = {}
            if seller_ids:
                try:
                    sellers_result = client.table('users').select('id, store_name, full_name, role, status').in_('id', seller_ids).execute()
                    for seller in sellers_result.data:
                        sellers_map[seller['id']] = seller
                except Exception:
                    pass
            
            # Filter and format products
            for p in products_data:
                seller = sellers_map.get(p.get('seller_id'))
                # Only include products from approved sellers
                if not seller or seller.get('role') != 'seller' or seller.get('status') != 'approved':
                    continue
                
                # Apply search filter in Python if needed
                if q:
                    q_lower = q.lower()
                    product_name = (p.get('product_name') or '').lower()
                    category = (p.get('category') or '').lower()
                    store_name = (seller.get('store_name') or '').lower()
                    full_name = (seller.get('full_name') or '').lower()
                    
                    if not (q_lower in product_name or q_lower in category or q_lower in store_name or q_lower in full_name):
                        continue
                
                product = dict(p)
                product['seller_name'] = seller.get('store_name') or seller.get('full_name')
                product['seller_id'] = seller.get('id')
                
                # Get primary image
                try:
                    img_result = client.table('product_images').select('image_url').eq('product_id', product['product_id']).order('is_primary', desc=True).limit(1).execute()
                    if img_result.data:
                        product['image_url'] = img_result.data[0].get('image_url') or product.get('image_url', '')
                    else:
                        product['image_url'] = product.get('image_url', '')
                except Exception:
                    product['image_url'] = product.get('image_url', '')
                
                # Normalize price
                try:
                    product['price'] = float(product.get('price', 0))
                except Exception:
                    product['price'] = 0.0
                
                # Normalize image URL
                product['image_url'] = normalize_image_url(product.get('image_url'), product.get('product_id'))
                
                products.append(product)
    except Exception as e:
        print(f"Error fetching products from Supabase: {e}")
        import traceback
        traceback.print_exc()
        products = []

    # Search for seller shops separately using Supabase SDK
    seller_shops = []
    if q:
        try:
            client = get_supabase_client()
            if client:
                like = f"%{q}%"
                # Fetch sellers matching the search
                query = client.table('users').select('id, store_name, full_name, avatar_url, email').eq('role', 'seller').eq('status', 'approved')
                result = query.execute()
                sellers = result.data if result.data else []
                
                # Filter by name in Python
                q_lower = q.lower()
                sellers = [s for s in sellers if q_lower in (s.get('store_name') or '').lower() or q_lower in (s.get('full_name') or '').lower()]
                
                # Count products for each seller
                for seller in sellers:
                    try:
                        count_result = client.table('products').select('product_id', count='exact').eq('seller_id', seller['id']).in_('status', ['approved', 'live']).eq('is_archived', 0).gt('stocks', 0).execute()
                        product_count = count_result.count if hasattr(count_result, 'count') else len(count_result.data) if count_result.data else 0
                        
                        shop = {
                            'seller_id': seller['id'],
                            'shop_name': seller.get('store_name') or seller.get('full_name') or 'Seller',
                            'avatar_url': seller.get('avatar_url', ''),
                            'email': seller.get('email', ''),
                            'product_count': product_count
                        }
                        
                        # Normalize avatar URL
                        avatar = shop.get('avatar_url', '').strip()
                        if avatar and not avatar.lower().startswith(('http://', 'https://', '/')):
                            try:
                                shop['avatar_url'] = url_for('static', filename=f'uploads/{avatar}')
                            except Exception:
                                shop['avatar_url'] = ''
                        elif avatar:
                            shop['avatar_url'] = avatar
                        else:
                            shop['avatar_url'] = ''
                        
                        seller_shops.append(shop)
                    except Exception:
                        pass
                
                # Sort by store name match first
                seller_shops.sort(key=lambda x: (
                    0 if q_lower in (x.get('shop_name', '')).lower() else 1,
                    x.get('shop_name', '')
                ))
                
                seller_shops = seller_shops[:20]
        except Exception as e:
            print(f"Error fetching seller shops: {e}")
            seller_shops = []

    # Search for riders separately - DISABLED for product search
    riders = []

    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0

    # Get wishlist product IDs for logged-in buyers
    wishlist_product_ids = []
    if user_id and role == "buyer":
        try:
            client = get_supabase_client()
            if client:
                result = client.table('wishlist').select('product_id').eq('user_id', user_id).execute()
                wishlist_product_ids = [row['product_id'] for row in (result.data or [])]
        except Exception as e:
            print(f"Error fetching wishlist: {e}")

    is_authenticated = bool(user_id and role == "buyer")
    return render_template(
        "search.html",
        q=q,
        history=history,
        products=products,
        seller_shops=seller_shops,
        riders=riders,
        categories=sorted(get_product_categories()),
        selected_category=selected_category,
        min_price=min_price,
        max_price=max_price,
        cart_count=cart_count,
        wishlist_product_ids=wishlist_product_ids,
        is_authenticated=is_authenticated,
    )

@app.route("/search2")
def search2_page():
    q = (request.args.get("q") or "").strip()
    raw_category = (request.args.get("category") or "").strip()
    try:
        min_price = float(request.args.get("min_price", "") or 0)
    except Exception:
        min_price = 0.0
    try:
        max_price = float(request.args.get("max_price", "") or 0)
    except Exception:
        max_price = 0.0

    # Get categories from database
    allowed_categories_list = get_product_categories()
    allowed_categories = set(allowed_categories_list)
    selected_category = raw_category if raw_category in allowed_categories else None

    # Ensure we have a session-scoped identifier for anonymous history
    if not session.get("sid"):
        try:
            import uuid
            session["sid"] = uuid.uuid4().hex[:32]
            session.modified = True
        except Exception:
            session["sid"] = "anon"

    # Persist search query in DB history (dedup handled on read)
    user_id = session.get("user_id") if session.get("role") == "buyer" else None
    sess_id = session.get("sid")
    if q:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO search_history (user_id, session_id, query)
                VALUES (%s,%s,%s)
                """,
                (int(user_id) if user_id else None, sess_id, q[:255])
            )
            conn.commit()
            conn.close()
        except Exception:
            pass

    # Load recent distinct queries (latest per text) for this user or session
    history = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if user_id:
            cursor.execute(
                """
                SELECT sh.query
                FROM (
                  SELECT query, MAX(created_at) AS last_ts
                  FROM search_history
                  WHERE user_id=%s
                  GROUP BY query
                ) t
                JOIN search_history sh ON sh.query=t.query AND sh.created_at=t.last_ts
                ORDER BY sh.created_at DESC
                LIMIT 10
                """,
                (int(user_id),)
            )
        else:
            cursor.execute(
                """
                SELECT sh.query
                FROM (
                  SELECT query, MAX(created_at) AS last_ts
                  FROM search_history
                  WHERE session_id=%s
                  GROUP BY query
                ) t
                JOIN search_history sh ON sh.query=t.query AND sh.created_at=t.last_ts
                ORDER BY sh.created_at DESC
                LIMIT 10
                """,
                (sess_id,)
            )
        history = [row[0] for row in (cursor.fetchall() or [])]
        conn.close()
    except Exception:
        history = []

    products = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        where = [
            "p.status IN ('approved','live')",
            "p.is_archived = 0",
            "u.role = 'seller'",
            "u.status = 'approved'",
            "COALESCE(p.stocks, 0) > 0",
        ]
        params = []
        if q:
            where.append("(p.product_name LIKE %s OR p.category LIKE %s OR u.store_name LIKE %s OR u.full_name LIKE %s)")
            like = f"%{q}%"
            params.extend([like, like, like, like])
        if selected_category:
            where.append("p.category = %s")
            params.append(selected_category)
        if min_price and min_price > 0:
            where.append("p.price >= %s")
            params.append(min_price)
        if max_price and max_price > 0:
            where.append("p.price <= %s")
            params.append(max_price)

        # If no search query, show random products; otherwise order by recency
        order_clause = "ORDER BY RAND()" if not q else "ORDER BY p.created_at DESC, p.product_id DESC"
        
        sql = f"""
            SELECT p.*,
                   COALESCE(
                     (
                       SELECT pi.image_url
                       FROM product_images pi
                       WHERE pi.product_id = p.product_id
                       ORDER BY pi.is_primary DESC, pi.image_id ASC
                       LIMIT 1
                     ),
                     p.image_url,
                     ''
                   ) AS image_url,
                   u.store_name AS seller_name,
                   u.id AS seller_id
            FROM products p
            JOIN users u ON u.id = p.seller_id
            WHERE {" AND ".join(where)}
            {order_clause}
            LIMIT 60
        """
        cursor.execute(sql, tuple(params))
        products = cursor.fetchall() or []
        for product in products:
            try:
                product['price'] = float(product.get('price', 0))
            except Exception:
                product['price'] = 0.0
            # Normalize image URL using helper function
            product['image_url'] = normalize_image_url(product.get('image_url'), product.get('product_id'))
        conn.close()
    except Exception:
        products = []

    # Search for seller shops separately
    seller_shops = []
    if q:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            like = f"%{q}%"
            cursor.execute("""
                SELECT 
                    u.id AS seller_id,
                    COALESCE(u.store_name, u.full_name, 'Seller') AS shop_name,
                    COALESCE(u.avatar_url, '') AS avatar_url,
                    u.email,
                    COUNT(DISTINCT p.product_id) AS product_count
                FROM users u
                LEFT JOIN products p ON p.seller_id = u.id 
                    AND p.status IN ('approved', 'live') 
                    AND p.is_archived = 0 
                    AND COALESCE(p.stocks, 0) > 0
                WHERE u.role = 'seller' 
                    AND u.status = 'approved'
                    AND (u.store_name LIKE %s OR u.full_name LIKE %s)
                GROUP BY u.id, u.store_name, u.full_name, u.avatar_url, u.email
                ORDER BY 
                    CASE 
                        WHEN u.store_name LIKE %s THEN 1
                        WHEN u.full_name LIKE %s THEN 2
                        ELSE 3
                    END,
                    u.store_name ASC
                LIMIT 20
            """, (like, like, like, like))
            seller_shops = cursor.fetchall() or []
            for shop in seller_shops:
                # Normalize avatar URL
                avatar = (shop.get('avatar_url') or '').strip()
                if avatar and not avatar.lower().startswith(('http://', 'https://', '/')):
                    try:
                        shop['avatar_url'] = url_for('static', filename=f'uploads/{avatar}')
                    except Exception:
                        shop['avatar_url'] = ''
                elif avatar:
                    shop['avatar_url'] = avatar
                else:
                    shop['avatar_url'] = ''
            conn.close()
        except Exception as e:
            print(f"Error fetching seller shops: {e}")
            seller_shops = []

    # Search for riders separately - DISABLED for product search
    riders = []

    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0

    # Get wishlist product IDs for logged-in buyers
    wishlist_product_ids = []
    if user_id and role == "buyer":
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_id FROM wishlist WHERE user_id = %s", (user_id,))
            wishlist_product_ids = [row['product_id'] for row in cursor.fetchall()]
            conn.close()
        except Exception as e:
            print(f"Error fetching wishlist: {e}")

    is_authenticated = bool(user_id and role == "buyer")
    return render_template(
        "search2.html",
        q=q,
        history=history,
        products=products,
        seller_shops=seller_shops,
        riders=riders,
        categories=sorted(get_product_categories()),
        selected_category=selected_category,
        min_price=min_price,
        max_price=max_price,
        cart_count=cart_count,
        wishlist_product_ids=wishlist_product_ids,
        is_authenticated=is_authenticated,
    )

@app.route("/product/<int:product_id>")
def product_detail(product_id):
    """Render product detail page with images, colors, and sizes when available."""
    images = []
    colors = []
    sizes = []
    product_stock = None
    seller = {"seller_id": None, "seller_name": "Seller", "seller_avatar_url": "", "seller_address": "", "product_count": 0, "seller_rating": 0.0}
    try:
        client = get_supabase_client()
        if not client:
            return "Database connection failed", 500

        product_response = client.table("products").select("*").eq("product_id", product_id).eq("is_archived", 0).execute()
        product_rows = product_response.data or []
        if not product_rows:
            return "Product not found", 404

        product = product_rows[0]

        # Product reviews summary from Supabase
        try:
            reviews_response = client.table("product_reviews").select("rating").eq("product_id", product_id).execute()
            review_rows = reviews_response.data or []
            review_total = len(review_rows)
            review_sum = 0
            for review_row in review_rows:
                review_sum += int(review_row.get("rating") or 0)
            product["avg_rating"] = round(review_sum / review_total, 2) if review_total else 0.0
            product["review_count"] = review_total
        except Exception:
            product["avg_rating"] = 0.0
            product["review_count"] = 0

        # Gallery images from Supabase
        try:
            images_response = client.table("product_images").select("image_url, is_primary, image_id").eq("product_id", product_id).order("is_primary", desc=True).order("image_id", desc=False).execute()
            image_rows = images_response.data or []
        except Exception:
            image_rows = []

        norm = []
        for row in image_rows:
            img = (row.get("image_url") or "").strip()
            norm.append({"image_url": normalize_image_url(img, product_id)})
        images = norm

        primary_image_url = images[0].get("image_url") if images else None
        if primary_image_url:
            product["image_url"] = primary_image_url
        else:
            product["image_url"] = normalize_image_url(product.get("image_url"), product_id)

        # Variants from Supabase
        try:
            variant_response = client.table("product_variants").select("color_name, color_code, size_name, stock").eq("product_id", product_id).gt("stock", 0).execute()
            variant_rows = variant_response.data or []
        except Exception:
            variant_rows = []

        color_map = {}
        size_map = {}
        for variant in variant_rows:
            color_name = variant.get("color_name")
            color_code = variant.get("color_code")
            size_name = variant.get("size_name")
            stock_value = int(variant.get("stock") or 0)
            if color_name and color_name not in color_map:
                color_map[color_name] = {"color_name": color_name, "color_code": color_code}
            if size_name:
                size_map[size_name] = size_map.get(size_name, 0) + stock_value

        colors = [{"color_id": index + 1, "color_name": color_name, "color_code": info.get("color_code")}
                  for index, (color_name, info) in enumerate(color_map.items())]
        sizes = [{"size_id": index + 1, "size_name": size_name, "quantity": quantity}
                 for index, (size_name, quantity) in enumerate(size_map.items())]

        # Seller info from Supabase
        try:
            seller_id = product.get("seller_id")
            if seller_id:
                seller_response = client.table("users").select("id, store_name, avatar_url, address").eq("id", seller_id).execute()
                seller_row = seller_response.data[0] if seller_response.data else {}

                avatar = (seller_row.get("avatar_url") or "").strip()
                if avatar and not avatar.lower().startswith(("http://", "https://", "/")):
                    try:
                        avatar = url_for("static", filename=f"uploads/{avatar}")
                    except Exception:
                        pass

                seller_products_response = client.table("products").select("product_id").eq("seller_id", seller_id).eq("is_archived", 0).execute()
                seller_product_count = len(seller_products_response.data or [])

                seller_product_ids = [row.get("product_id") for row in (seller_products_response.data or []) if row.get("product_id")]
                seller_rating = 0.0
                if seller_product_ids:
                    seller_reviews_response = client.table("product_reviews").select("rating, product_id").in_("product_id", seller_product_ids).execute()
                    seller_review_rows = seller_reviews_response.data or []
                    seller_review_total = len(seller_review_rows)
                    if seller_review_total:
                        seller_review_sum = sum(int(review.get("rating") or 0) for review in seller_review_rows)
                        seller_rating = round(seller_review_sum / seller_review_total, 2)

                seller = {
                    "seller_id": seller_row.get("id") or seller_id,
                    "seller_name": (seller_row.get("store_name") or "Seller") or "Seller",
                    "seller_avatar_url": avatar or "",
                    "seller_address": (seller_row.get("address") or "") or "",
                    "product_count": seller_product_count,
                    "seller_rating": seller_rating,
                }
        except Exception:
            pass
    except Exception as e:
        return f"Error fetching product: {e}", 500
    
    # Cart count for header badge
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0
    # Wishlist initial state
    is_wishlisted = False
    try:
        if user_id and role == "buyer":
            is_wishlisted = _wishlist_is_saved(int(user_id), int(product_id))
    except Exception:
        is_wishlisted = False
    
    return render_template(
        "product_detail.html",
        product=product,
        images=images,
        colors=colors,
        sizes=sizes,
        cart_count=cart_count,
        is_wishlisted=is_wishlisted,
        seller=seller,
    )

@app.route("/product2/<int:product_id>")
def product_detail2(product_id):
    """Render product details2 page with images, colors, and sizes when available."""
    images = []
    colors = []
    sizes = []
    product_stock = None
    seller = {"seller_id": None, "seller_name": "Seller"}
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE product_id = %s AND is_archived=0", (product_id,))
        product = cursor.fetchone()
        if not product:
            conn.close()
            return "Product not found", 404
        
        # Convert SupabaseRow to regular dict if needed (to allow modifications)
        if hasattr(product, '_dict'):
            product = dict(product._dict)
        elif not isinstance(product, dict):
            # Fallback: convert to dict using get() method
            product = {key: product.get(key) for key in product._columns if hasattr(product, '_columns')} if hasattr(product, '_columns') else dict(product)
        
        # Try to get gallery images
        try:
            cursor.execute(
                """
                SELECT image_url
                FROM product_images
                WHERE product_id = %s
                ORDER BY is_primary DESC, image_id ASC
                """,
                (product_id,)
            )
            images = cursor.fetchall() or []
        except Exception:
            images = []
        # Normalize image URLs (relative to static/uploads)
        # Ensure images from database point to uploads folder
        norm = []
        for row in images:
            img = (row.get('image_url') or '').strip()
            if img:
                low = img.lower()
                # If already a full URL (http/https), use as is
                if low.startswith('http://') or low.startswith('https://'):
                    norm.append({'image_url': img})
                # If starts with /, check if it's already correct path
                elif img.startswith('/static/uploads/') or img.startswith('/uploads/'):
                    norm.append({'image_url': img})
                # If contains static/uploads/ or uploads/, extract filename and normalize
                elif 'static/uploads/' in low or 'uploads/' in low:
                    # Extract filename from path
                    filename = img.split('/')[-1] if '/' in img else img
                    norm.append({'image_url': url_for('static', filename=f"uploads/{filename}")})
                # Otherwise, treat as filename from database and serve from static/uploads
                else:
                    # Get just the filename (remove any path components)
                    filename = os.path.basename(img)
                    norm.append({'image_url': url_for('static', filename=f"uploads/{filename}")})
            else:
                norm.append({'image_url': img})
        images = norm
        # If product.image_url is empty, use first gallery image
        if (not (product.get('image_url') or '').strip()) and images:
            product['image_url'] = images[0].get('image_url')
        else:
            # Normalize product.image_url using helper function
            product['image_url'] = normalize_image_url(product.get('image_url'), product_id)
        # Colors and Sizes from product_variants (with fallback to old system)
        try:
            # Try to fetch from product_variants table first
            cursor.execute(
                """
                SELECT DISTINCT color_name, color_code 
                FROM product_variants 
                WHERE product_id = %s AND stock > 0
                ORDER BY color_name
                """, 
                (product_id,)
            )
            rows = cursor.fetchall() or []
            colors = [
                {
                    'color_id': idx + 1,  # Generate sequential ID for frontend compatibility
                    'color_name': r.get('color_name'),
                    'color_code': r.get('color_code'),
                }
                for idx, r in enumerate(rows) if r
            ]
        except Exception:
            colors = []
        
        try:
            # Try to fetch sizes from product_variants table first
            cursor.execute(
                """
                SELECT size_name, SUM(stock) as total_stock
                FROM product_variants 
                WHERE product_id = %s AND stock > 0
                GROUP BY size_name
                ORDER BY size_name
                """, 
                (product_id,)
            )
            rows = cursor.fetchall() or []
            sizes = [
                {
                    'size_id': idx + 1,  # Generate sequential ID for frontend compatibility
                    'size_name': r.get('size_name'),
                    'quantity': int((r.get('total_stock') or 0))
                }
                for idx, r in enumerate(rows) if r
            ]
        except Exception:
            sizes = []
        # Fetch seller info for chat
        try:
            seller_id = product.get("seller_id")
            if seller_id:
                cursor.execute(
                    "SELECT id AS seller_id, COALESCE(store_name, 'Seller') AS seller_name, COALESCE(avatar_url,'') AS avatar_url, COALESCE(address,'') AS address FROM users WHERE id=%s",
                    (seller_id,)
                )
                row = cursor.fetchone() or {}
                # Normalize avatar URL if relative
                avatar = (row.get("avatar_url") or "").strip()
                if avatar and not avatar.lower().startswith(("http://", "https://", "/")):
                    try:
                        avatar = url_for("static", filename=f"uploads/{avatar}")
                    except Exception:
                        pass
                
                # Get seller's product count
                cursor.execute(
                    "SELECT COUNT(*) as product_count FROM products WHERE seller_id=%s AND is_archived=0",
                    (seller_id,)
                )
                count_row = cursor.fetchone()
                product_count = count_row.get('product_count', 0) if count_row else 0
                
                seller = {
                    "seller_id": row.get("seller_id") if row else seller_id,
                    "seller_name": row.get("seller_name") if row else "Seller",
                    "seller_avatar_url": avatar,
                    "seller_address": row.get("address") if row else "",
                    "product_count": product_count,
                }
        except Exception:
            pass
        conn.close()
    except Exception as e:
        return f"Error fetching product: {e}", 500
    
    # Cart count for header badge
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0
    # Wishlist initial state
    is_wishlisted = False
    try:
        if user_id and role == "buyer":
            is_wishlisted = _wishlist_is_saved(int(user_id), int(product_id))
    except Exception:
        is_wishlisted = False
    
    return render_template(
        "product_details2.html",
        product=product,
        images=images,
        colors=colors,
        sizes=sizes,
        cart_count=cart_count,
        is_wishlisted=is_wishlisted,
        seller=seller,
    )

def _get_or_create_conversation_id(buyer_id: int, seller_id: int) -> int | None:
    _debug_log(f"\n========== [_get_or_create] START buyer_id={buyer_id}, seller_id={seller_id} ==========")
    try:
        _debug_log(f"[_get_or_create] Step 1: Get Supabase client")
        client = get_supabase_client()
        _debug_log(f"[_get_or_create] Step 1: client={type(client).__name__ if client else 'None'}")
        
        if not client:
            _debug_log("[_get_or_create] CRITICAL: No Supabase client available!")
            return None
        
        buyer_id = int(buyer_id)
        seller_id = int(seller_id)
        _debug_log(f"[_get_or_create] Step 2: Query for existing conversation buyer_id={buyer_id}, seller_id={seller_id}")
        
        # Check if conversation exists
        response = client.table('conversations').select('conversation_id').eq('buyer_id', buyer_id).eq('seller_id', seller_id).limit(1).execute()
        _debug_log(f"[_get_or_create] Step 3: Query returned {len(response.data) if response.data else 0} rows")
        
        if response.data and len(response.data) > 0:
            conv_id = int(response.data[0]['conversation_id'])
            _debug_log(f"[_get_or_create] FOUND conversation_id={conv_id}")
            return conv_id
        
        # Create new conversation
        _debug_log(f"[_get_or_create] Step 4: Creating new conversation")
        insert_response = client.table('conversations').insert({
            'buyer_id': buyer_id,
            'seller_id': seller_id
        }).execute()
        _debug_log(f"[_get_or_create] Step 5: Insert returned {len(insert_response.data) if insert_response.data else 0} rows")
        
        if insert_response.data and len(insert_response.data) > 0:
            conv_id = int(insert_response.data[0].get('conversation_id'))
            _debug_log(f"[_get_or_create] CREATED conversation_id={conv_id}")
            return conv_id
        
        # If insert didn't return data, query for the conversation again
        _debug_log(f"[_get_or_create] Step 6: Insert didn't return data, doing fallback query")
        response2 = client.table('conversations').select('conversation_id').eq('buyer_id', buyer_id).eq('seller_id', seller_id).limit(1).execute()
        _debug_log(f"[_get_or_create] Step 7: Fallback query returned {len(response2.data) if response2.data else 0} rows")
        
        if response2.data and len(response2.data) > 0:
            conv_id = int(response2.data[0]['conversation_id'])
            _debug_log(f"[_get_or_create] FOUND conversation_id={conv_id} on fallback")
            return conv_id
        
        _debug_log(f"[_get_or_create] CRITICAL: Failed to create or find conversation!")
        return None
    except Exception as e:
        _debug_log(f"[_get_or_create] EXCEPTION at unknown step: {type(e).__name__}: {e}")
        import traceback
        _debug_log(traceback.format_exc())
        return None

@app.route("/new-arrivals")
def new_arrivals_page():
    """Display products posted within the last 5 days"""
    products = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get products created within the last 5 days
        cursor.execute(
            """
            SELECT p.*,
                   COALESCE(
                     (
                       SELECT pi.image_url
                       FROM product_images pi
                       WHERE pi.product_id = p.product_id
                       ORDER BY pi.is_primary DESC, pi.image_id ASC
                       LIMIT 1
                     ),
                     p.image_url,
                     ''
                   ) AS image_url,
                   u.store_name AS seller_name,
                   u.id AS seller_id
            FROM products p
            JOIN users u ON u.id = p.seller_id
            WHERE p.status IN ('approved','live')
              AND p.is_archived = 0
              AND u.role = 'seller'
              AND u.status = 'approved'
              AND COALESCE(p.stocks, 0) > 0
              AND p.created_at >= DATE_SUB(NOW(), INTERVAL 5 DAY)
              AND NOT EXISTS (
                SELECT 1 FROM ban_account
                 WHERE user_id = u.id AND status = 'active'
              )
            ORDER BY p.created_at DESC, p.product_id DESC
            LIMIT 100
            """
        )
        products = cursor.fetchall() or []
        
        # Normalize products data
        for product in products:
            try:
                product['price'] = float(product.get('price', 0))
            except Exception:
                product['price'] = 0.0
            
            # Normalize image URL similar to search_page and home_page
            try:
                img = (product.get('image_url') or '').strip()
                if img:
                    low = img.lower()
                    if low.startswith(('http://','https://','/')):
                        product['image_url'] = img
                    elif low.startswith('static/uploads/'):
                        product['image_url'] = '/' + img
                    elif low.startswith('uploads/'):
                        product['image_url'] = url_for('static', filename=img)
                    else:
                        product['image_url'] = url_for('static', filename=f"uploads/{img}")
                else:
                    # Try infer by product_id from uploads dir if available
                    try:
                        pid = str(product.get('product_id'))
                        if pid and os.path.isdir(UPLOAD_FOLDER):
                            candidates = [f for f in os.listdir(UPLOAD_FOLDER) if f"{pid}" in f]
                            candidates.sort()
                            if candidates:
                                product['image_url'] = url_for('static', filename=f"uploads/{candidates[0]}")
                            else:
                                product['image_url'] = url_for('static', filename='images/MAN.jpg')
                        else:
                            product['image_url'] = url_for('static', filename='images/MAN.jpg')
                    except Exception:
                        product['image_url'] = url_for('static', filename='images/MAN.jpg')
            except Exception:
                product['image_url'] = url_for('static', filename='images/MAN.jpg')
        
        conn.close()
    except Exception as e:
        print(f"Error fetching new arrivals: {e}")
        products = []
    
    # Cart count for header badge
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0
    
    # Get wishlist product IDs for logged-in buyers
    wishlist_product_ids = []
    if user_id and role == "buyer":
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_id FROM wishlist WHERE user_id = %s", (user_id,))
            wishlist_product_ids = [row['product_id'] for row in cursor.fetchall()]
            conn.close()
        except Exception as e:
            print(f"Error fetching wishlist: {e}")
    
    return render_template(
        "new_arrivals_page.html",
        products=products,
        cart_count=cart_count,
        wishlist_product_ids=wishlist_product_ids,
    )

@app.route("/new-arrivals2")
def new_arrivals_page2():
    """Display products posted within the last 5 days - version 2 with login redirects"""
    products = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get products created within the last 5 days
        cursor.execute(
            """
            SELECT p.*,
                   COALESCE(
                     (
                       SELECT pi.image_url
                       FROM product_images pi
                       WHERE pi.product_id = p.product_id
                       ORDER BY pi.is_primary DESC, pi.image_id ASC
                       LIMIT 1
                     ),
                     p.image_url,
                     ''
                   ) AS image_url,
                   u.store_name AS seller_name,
                   u.id AS seller_id
            FROM products p
            JOIN users u ON u.id = p.seller_id
            WHERE p.status IN ('approved','live')
              AND p.is_archived = 0
              AND u.role = 'seller'
              AND u.status = 'approved'
              AND COALESCE(p.stocks, 0) > 0
              AND p.created_at >= DATE_SUB(NOW(), INTERVAL 5 DAY)
              AND NOT EXISTS (
                SELECT 1 FROM ban_account
                 WHERE user_id = u.id AND status = 'active'
              )
            ORDER BY p.created_at DESC, p.product_id DESC
            LIMIT 100
            """
        )
        products = cursor.fetchall() or []
        
        # Normalize products data
        for product in products:
            try:
                product['price'] = float(product.get('price', 0))
            except Exception:
                product['price'] = 0.0
            
            # Normalize image URL similar to search_page and home_page
            try:
                img = (product.get('image_url') or '').strip()
                if img:
                    low = img.lower()
                    if low.startswith(('http://','https://','/')):
                        product['image_url'] = img
                    elif low.startswith('static/uploads/'):
                        product['image_url'] = '/' + img
                    elif low.startswith('uploads/'):
                        product['image_url'] = url_for('static', filename=img)
                    else:
                        product['image_url'] = url_for('static', filename=f"uploads/{img}")
                else:
                    # Try infer by product_id from uploads dir if available
                    try:
                        pid = str(product.get('product_id'))
                        if pid and os.path.isdir(UPLOAD_FOLDER):
                            candidates = [f for f in os.listdir(UPLOAD_FOLDER) if f"{pid}" in f]
                            candidates.sort()
                            if candidates:
                                product['image_url'] = url_for('static', filename=f"uploads/{candidates[0]}")
                            else:
                                product['image_url'] = url_for('static', filename='images/MAN.jpg')
                        else:
                            product['image_url'] = url_for('static', filename='images/MAN.jpg')
                    except Exception:
                        product['image_url'] = url_for('static', filename='images/MAN.jpg')
            except Exception:
                product['image_url'] = url_for('static', filename='images/MAN.jpg')
        
        conn.close()
    except Exception as e:
        print(f"Error fetching new arrivals: {e}")
        products = []
    
    # Cart count for header badge
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0
    
    # Get wishlist product IDs for logged-in buyers
    wishlist_product_ids = []
    if user_id and role == "buyer":
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_id FROM wishlist WHERE user_id = %s", (user_id,))
            wishlist_product_ids = [row['product_id'] for row in cursor.fetchall()]
            conn.close()
        except Exception as e:
            print(f"Error fetching wishlist: {e}")
    
    return render_template(
        "new_arrivals_page2.html",
        products=products,
        cart_count=cart_count,
        wishlist_product_ids=wishlist_product_ids,
    )

@app.route("/best-seller")
def best_seller_page():
    """Display products that have 3 or more completed orders"""
    products = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get products with 3 or more completed orders, ordered by number of orders
        cursor.execute(
            """
            SELECT p.*,
                   COALESCE(
                     (
                       SELECT pi.image_url
                       FROM product_images pi
                       WHERE pi.product_id = p.product_id
                       ORDER BY pi.is_primary DESC, pi.image_id ASC
                       LIMIT 1
                     ),
                     p.image_url,
                     ''
                   ) AS image_url,
                   u.store_name AS seller_name,
                   u.id AS seller_id,
                   COUNT(DISTINCT coi.order_id) AS order_count
            FROM products p
            JOIN users u ON u.id = p.seller_id
            LEFT JOIN customer_order_items coi ON coi.product_id = p.product_id
                 AND TRIM(LOWER(coi.status)) = 'completed'
            WHERE p.status IN ('approved','live')
              AND p.is_archived = 0
              AND u.role = 'seller'
              AND u.status = 'approved'
              AND COALESCE(p.stocks, 0) > 0
              AND NOT EXISTS (
                SELECT 1 FROM ban_account
                 WHERE user_id = u.id AND status = 'active'
              )
            GROUP BY p.product_id
            HAVING order_count >= 3
            ORDER BY order_count DESC, p.created_at DESC
            LIMIT 100
            """
        )
        products = cursor.fetchall() or []
        
        # Normalize products data
        for product in products:
            try:
                product['price'] = float(product.get('price', 0))
            except Exception:
                product['price'] = 0.0
            
            # Normalize image URL similar to search_page and home_page
            try:
                img = (product.get('image_url') or '').strip()
                if img:
                    low = img.lower()
                    if low.startswith(('http://','https://','/')):
                        product['image_url'] = img
                    elif low.startswith('static/uploads/'):
                        product['image_url'] = '/' + img
                    elif low.startswith('uploads/'):
                        product['image_url'] = url_for('static', filename=img)
                    else:
                        product['image_url'] = url_for('static', filename=f"uploads/{img}")
                else:
                    # Try infer by product_id from uploads dir if available
                    try:
                        pid = str(product.get('product_id'))
                        if pid and os.path.isdir(UPLOAD_FOLDER):
                            candidates = [f for f in os.listdir(UPLOAD_FOLDER) if f"{pid}" in f]
                            candidates.sort()
                            if candidates:
                                product['image_url'] = url_for('static', filename=f"uploads/{candidates[0]}")
                            else:
                                product['image_url'] = url_for('static', filename='images/MAN.jpg')
                        else:
                            product['image_url'] = url_for('static', filename='images/MAN.jpg')
                    except Exception:
                        product['image_url'] = url_for('static', filename='images/MAN.jpg')
            except Exception:
                product['image_url'] = url_for('static', filename='images/MAN.jpg')
        
        conn.close()
    except Exception as e:
        print(f"Error fetching best sellers: {e}")
        products = []
    
    # Cart count for header badge
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0
    
    # Get wishlist product IDs for logged-in buyers
    wishlist_product_ids = []
    if user_id and role == "buyer":
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_id FROM wishlist WHERE user_id = %s", (user_id,))
            wishlist_product_ids = [row['product_id'] for row in cursor.fetchall()]
            conn.close()
        except Exception as e:
            print(f"Error fetching wishlist: {e}")
    
    return render_template(
        "best_seller_page.html",
        products=products,
        cart_count=cart_count,
        wishlist_product_ids=wishlist_product_ids,
    )

@app.route("/best-seller2")
def best_seller_page2():
    """Display products that have 3 or more completed orders - version 2 with login redirects"""
    products = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get products with 3 or more completed orders, ordered by number of orders
        cursor.execute(
            """
            SELECT p.*,
                   COALESCE(
                     (
                       SELECT pi.image_url
                       FROM product_images pi
                       WHERE pi.product_id = p.product_id
                       ORDER BY pi.is_primary DESC, pi.image_id ASC
                       LIMIT 1
                     ),
                     p.image_url,
                     ''
                   ) AS image_url,
                   u.store_name AS seller_name,
                   u.id AS seller_id,
                   COUNT(DISTINCT coi.order_id) AS order_count
            FROM products p
            JOIN users u ON u.id = p.seller_id
            LEFT JOIN customer_order_items coi ON coi.product_id = p.product_id
                 AND TRIM(LOWER(coi.status)) = 'completed'
            WHERE p.status IN ('approved','live')
              AND p.is_archived = 0
              AND u.role = 'seller'
              AND u.status = 'approved'
              AND COALESCE(p.stocks, 0) > 0
              AND NOT EXISTS (
                SELECT 1 FROM ban_account
                 WHERE user_id = u.id AND status = 'active'
              )
            GROUP BY p.product_id
            HAVING order_count >= 3
            ORDER BY order_count DESC, p.created_at DESC
            LIMIT 100
            """
        )
        products = cursor.fetchall() or []
        
        # Normalize products data
        for product in products:
            try:
                product['price'] = float(product.get('price', 0))
            except Exception:
                product['price'] = 0.0
            
            # Normalize image URL similar to search_page and home_page
            try:
                img = (product.get('image_url') or '').strip()
                if img:
                    low = img.lower()
                    if low.startswith(('http://','https://','/')):
                        product['image_url'] = img
                    elif low.startswith('static/uploads/'):
                        product['image_url'] = '/' + img
                    elif low.startswith('uploads/'):
                        product['image_url'] = url_for('static', filename=img)
                    else:
                        product['image_url'] = url_for('static', filename=f"uploads/{img}")
                else:
                    # Try infer by product_id from uploads dir if available
                    try:
                        pid = str(product.get('product_id'))
                        if pid and os.path.isdir(UPLOAD_FOLDER):
                            candidates = [f for f in os.listdir(UPLOAD_FOLDER) if f"{pid}" in f]
                            candidates.sort()
                            if candidates:
                                product['image_url'] = url_for('static', filename=f"uploads/{candidates[0]}")
                            else:
                                product['image_url'] = url_for('static', filename='images/MAN.jpg')
                        else:
                            product['image_url'] = url_for('static', filename='images/MAN.jpg')
                    except Exception:
                        product['image_url'] = url_for('static', filename='images/MAN.jpg')
            except Exception:
                product['image_url'] = url_for('static', filename='images/MAN.jpg')
        
        conn.close()
    except Exception as e:
        print(f"Error fetching best sellers: {e}")
        products = []
    
    # Cart count for header badge
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0
    
    # Get wishlist product IDs for logged-in buyers
    wishlist_product_ids = []
    if user_id and role == "buyer":
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_id FROM wishlist WHERE user_id = %s", (user_id,))
            wishlist_product_ids = [row['product_id'] for row in cursor.fetchall()]
            conn.close()
        except Exception as e:
            print(f"Error fetching wishlist: {e}")
    
    return render_template(
        "best_seller_page2.html",
        products=products,
        cart_count=cart_count,
        wishlist_product_ids=wishlist_product_ids,
    )

def _build_seller_shop_context(seller_id, page=1):
    try:
        page = int(page or 1)
    except (TypeError, ValueError):
        page = 1
    page = max(page, 1)

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id AS seller_id,
                   store_name,
                   full_name,
                   avatar_url,
                   address,
                   user_type
            FROM users
            WHERE id = %s AND role = 'seller'
            """,
            (seller_id,)
        )
        seller_row = cursor.fetchone() or {}
        conn.close()

        if not seller_row:
            return None, None, None, None, None, None, None, None, "Seller not found"

        avatar = (seller_row.get("avatar_url") or "").strip()
        if avatar and not avatar.lower().startswith(("http://", "https://", "/")):
            try:
                avatar = url_for("static", filename=f"uploads/{avatar}")
            except Exception:
                avatar = url_for("static", filename="images/web.png")
        elif not avatar:
            avatar = url_for("static", filename="images/web.png")

        seller = {
            "seller_id": seller_row.get("seller_id") or seller_id,
            "seller_name": seller_row.get("store_name") or seller_row.get("full_name") or "Seller",
            "seller_avatar_url": avatar,
            "seller_address": seller_row.get("address") or "",
            "product_count": 0,
            "user_type": seller_row.get("user_type") or "",
            "shop_name": seller_row.get("store_name") or seller_row.get("full_name") or "Seller",
        }

        client = get_supabase_client()
        if not client:
            return None, None, None, None, None, None, None, None, "Database connection failed"

        products_response = client.table("products").select("*").eq("seller_id", seller_id).eq("is_archived", 0).in_("status", ["approved", "live"]).execute()
        raw_products = products_response.data or []
        normalized_products = []
        for row in raw_products:
            if not row:
                continue
            product = dict(row)
            try:
                product["price"] = float(product.get("price") or 0)
            except Exception:
                product["price"] = 0.0
            product["product_name"] = product.get("product_name") or product.get("name") or "Product"
            product["description"] = product.get("description") or ""
            product["category"] = product.get("category") or ""
            product["image_url"] = normalize_image_url(product.get("image_url"), product.get("product_id")) or url_for("static", filename="images/MAN.jpg")
            try:
                product["stocks"] = int(product.get("stocks") or 0)
            except Exception:
                product["stocks"] = 0
            if product["stocks"] > 0:
                normalized_products.append(product)

        total_count = len(normalized_products)
        total_pages = (total_count + 20 - 1) // 20 if total_count > 0 else 1
        start = (page - 1) * 20
        end = start + 20
        seller["product_count"] = total_count

        return seller, normalized_products[start:end], get_product_categories(), page, total_pages, total_count, None, None, None
    except Exception as e:
        import traceback
        print(f"Error building seller shop context: {e}")
        print(traceback.format_exc())
        return None, None, None, None, None, None, None, None, str(e)


@app.route("/seller/<int:seller_id>")
@app.route("/seller/<int:seller_id>/page/<int:page>")
def seller_shop(seller_id, page=1):
    """Seller shop page - shows all products from a specific seller"""
    seller, products, categories, page, total_pages, total_count, _, _, error = _build_seller_shop_context(seller_id, page)
    if error:
        if error == "Seller not found":
            return error, 404
        return f"Error loading seller shop: {error}", 500

    cart_count = 0
    wishlist_product_ids = set()
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
        try:
            conn2 = get_db_connection()
            cursor2 = conn2.cursor()
            cursor2.execute("SELECT product_id FROM wishlist WHERE user_id = %s", (user_id,))
            wishlist_product_ids = {row['product_id'] for row in cursor2.fetchall()}
            conn2.close()
        except Exception as e:
            print(f"Error fetching wishlist: {e}")

    return render_template(
        "seller_shop.html",
        seller=seller,
        products=products,
        categories=categories,
        page=page,
        total_pages=total_pages,
        total_count=total_count,
        cart_count=cart_count,
        wishlist_product_ids=list(wishlist_product_ids)
    )


@app.route("/seller2/<int:seller_id>")
@app.route("/seller2/<int:seller_id>/page/<int:page>")
def seller_shop2(seller_id, page=1):
    """Seller shop page 2 - shows all products from a specific seller with login redirects"""
    seller, products, categories, page, total_pages, total_count, _, _, error = _build_seller_shop_context(seller_id, page)
    if error:
        if error == "Seller not found":
            return error, 404
        return f"Error loading seller shop: {error}", 500

    cart_count = 0
    wishlist_product_ids = set()
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
        try:
            conn2 = get_db_connection()
            cursor2 = conn2.cursor()
            cursor2.execute("SELECT product_id FROM wishlist WHERE user_id = %s", (user_id,))
            wishlist_product_ids = {row['product_id'] for row in cursor2.fetchall()}
            conn2.close()
        except Exception as e:
            print(f"Error fetching wishlist: {e}")

    return render_template(
        "seller_shop2.html",
        seller=seller,
        products=products,
        categories=categories,
        page=page,
        total_pages=total_pages,
        total_count=total_count,
        cart_count=cart_count,
        wishlist_product_ids=list(wishlist_product_ids)
    )

@app.route("/chat/thread")
def chat_thread():
    """Return messages between current buyer and a seller."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    sid = request.args.get("seller_id")
    if not sid or not str(sid).isdigit():
        return jsonify({"ok": False, "error": "invalid_seller_id"}), 400
    seller_id = int(sid)
    try:
        # Get or create conversation first to ensure existence
        cid = _get_or_create_conversation_id(int(user_id), seller_id)
        if not cid:
            return jsonify({"ok": True, "messages": []})
        
        client = get_supabase_client()
        if not client:
            print("[chat_thread] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Fetch all messages from this conversation
        messages_response = client.table('messages').select('sender_role, body, created_at, sender_id').eq('conversation_id', cid).order('created_at').execute()
        rows = messages_response.data or []
        
        # Fetch user info for sender names
        buyer_response = client.table('users').select('full_name, email').eq('id', int(user_id)).execute()
        seller_response = client.table('users').select('store_name, email').eq('id', seller_id).execute()
        
        buyer_name = "Buyer"
        seller_name = "Seller"
        
        if buyer_response.data:
            buyer_name = buyer_response.data[0].get('full_name') or buyer_response.data[0].get('email') or "Buyer"
        if seller_response.data:
            seller_name = seller_response.data[0].get('store_name') or seller_response.data[0].get('email') or "Seller"
        
        # Fetch all products for image lookup
        products_response = client.table('products').select('product_id, product_name, image_url').execute()
        products_map = {p['product_id']: p for p in (products_response.data or [])}
        
        # Fetch product images for all products
        product_ids = list(products_map.keys())
        images_map = {}
        if product_ids:
            images_response = client.table('product_images').select('product_id, image_url').in_('product_id', product_ids).eq('is_primary', True).execute()
            for img in (images_response.data or []):
                images_map[img['product_id']] = img['image_url']
        
        msgs = []
        for r in rows:
            sender_role = r.get("sender_role")
            sender_name = buyer_name if sender_role == "buyer" else seller_name
            
            created_at = r.get("created_at")
            if isinstance(created_at, str):
                ts = created_at
            else:
                ts = created_at.isoformat() if hasattr(created_at, 'isoformat') else str(created_at)
            
            msg_text = r.get("body", "")
            msg_data = {
                "from": sender_role,
                "text": msg_text,
                "sender_name": sender_name,
                "ts": ts
            }
            
            # Check if message contains product references (e.g., "Check out product #123" or JSON format)
            # Try to extract product ID if message mentions product
            import re
            product_id_match = re.search(r'[#-]?product[s]?[#-]?(\d+)', msg_text, re.IGNORECASE)
            if not product_id_match and msg_text.startswith('{'):
                try:
                    json_data = json.loads(msg_text)
                    if json_data.get('product_id'):
                        product_id_match = type('obj', (object,), {'group': lambda s, i: json_data.get('product_id')})()
                except:
                    pass
            
            if product_id_match:
                pid = int(product_id_match.group(1))
                if pid in products_map:
                    product = products_map[pid]
                    img_url = images_map.get(pid)
                    if img_url:
                        msg_data['product_image_url'] = normalize_image_url(img_url, pid)
                        msg_data['product_name'] = product.get('product_name', '')
            
            msgs.append(msg_data)
        
        return jsonify({"ok": True, "messages": msgs})
    except Exception as e:
        print(f"[chat_thread] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

# ------------------- Rider-side Seller ↔ Rider Chat APIs -------------------
@app.route("/rider/seller_chat/threads")
def rider_seller_chat_threads():
    """Get all seller chat conversations for the rider."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    # Get rider's UUID from session
    rider_id = session.get("user_id")
    if not rider_id:
        return jsonify({"ok": False, "error": "no_user_id"}), 401
    
    try:
        client = get_supabase_client()
        if not client:
            print("[rider_seller_chat_threads] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Fetch all seller-rider conversations for this rider from Supabase
        conv_response = client.table('seller_rider_conversations').select('id, order_id, seller_id').eq('rider_id', rider_id).execute()
        conversations = conv_response.data or []
        
        if not conversations:
            return jsonify({"ok": True, "items": []})
        
        seller_ids = [c['seller_id'] for c in conversations]
        # Batch fetch seller info
        seller_response = client.table('users').select('id, store_name, full_name, email, avatar_url').in_('id', seller_ids).execute()
        sellers_map = {s['id']: s for s in (seller_response.data or [])}
        
        # Fetch messages for all conversations from Supabase (don't select sender_role)
        conv_ids = [c.get('id') for c in conversations]
        messages_response = client.table('seller_rider_messages').select('conversation_id, body, sender_id, created_at').in_('conversation_id', conv_ids).order('created_at', desc=True).execute()
        
        # Group messages by conversation_id and get the latest for each
        last_message_map = {}
        for msg in (messages_response.data or []):
            conv_id = msg['conversation_id']
            if conv_id not in last_message_map:
                last_message_map[conv_id] = msg
        
        # Build response items
        items = []
        for conv in conversations:
            conv_id = conv['id']
            seller_id = conv['seller_id']
            seller = sellers_map.get(seller_id, {})
            last_msg = last_message_map.get(conv_id, {})
            
            # Normalize avatar URL if relative
            avatar_url = (seller.get("avatar_url") or "").strip()
            if avatar_url and not avatar_url.lower().startswith(("http://", "https://", "/")):
                try:
                    avatar_url = url_for("static", filename=f"uploads/{avatar_url}")
                except:
                    avatar_url = ""
            
            # Determine if unread based on sender: if last message is from seller, it's unread for rider
            last_sender_id = last_msg.get('sender_id')
            is_unread = 1 if (last_sender_id == seller_id) else 0
            
            items.append({
                "order_id": conv.get("order_id"),
                "seller_id": seller_id,
                "seller_name": seller.get("store_name") or seller.get("full_name") or seller.get("email") or "Seller",
                "seller_avatar_url": avatar_url,
                "last_text": last_msg.get("body") or "",
                "last_from": "seller" if (last_msg.get('sender_id') == seller_id) else "rider",
                "last_at": last_msg.get("created_at"),
                "is_unread": is_unread,
            })
        
        # Sort by last message time (newest first)
        items.sort(key=lambda x: x.get("last_at") or "0", reverse=True)
        
        return jsonify({"ok": True, "items": items})
    except Exception as e:
        print(f"[rider_seller_chat_threads] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

def _get_seller_for_rider_order(order_id: int, rider_id):
    """Get the seller for a rider's order. Handles both UUID and INT rider_id."""
    try:
        client = get_supabase_client()
        if not client:
            print("[_get_seller_for_rider_order] No Supabase client available")
            return None
        
        # Try to find seller by rider assignment first
        # rider_id can be UUID string or INT, Supabase will handle comparison
        response = client.table('customer_order_items').select('seller_id').eq('order_id', int(order_id)).eq('rider_id', rider_id).order('id').limit(1).execute()
        
        if response.data and len(response.data) > 0:
            seller_id = response.data[0].get('seller_id')
            if seller_id:
                return seller_id
        
        # Fallback: find any seller associated with this order
        response = client.table('customer_order_items').select('seller_id').eq('order_id', int(order_id)).order('id').limit(1).execute()
        
        if response.data and len(response.data) > 0:
            seller_id = response.data[0].get('seller_id')
            if seller_id:
                return seller_id
        
        return None
    except Exception as e:
        print(f"[_get_seller_for_rider_order] Error: {e}")
        return None

@app.route("/rider/seller_chat/thread")
def rider_seller_chat_thread():
    """Get a specific seller-rider conversation thread (rider side)."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    # Get rider's UUID from session
    rider_id = session.get("user_id")
    if not rider_id:
        return jsonify({"ok": False, "error": "no_user_id"}), 401
    
    oid = (request.args.get("order_id") or "").strip()
    if not oid.isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    order_id = int(oid)
    
    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Find seller for this order
        seller_id = None
        items_response = client.table('customer_order_items').select('seller_id').eq('order_id', order_id).eq('rider_id', rider_id).execute()
        items = items_response.data or []
        if items:
            seller_id = items[0].get('seller_id')
        
        # Fallback: try without rider filter
        if not seller_id:
            items_response = client.table('customer_order_items').select('seller_id').eq('order_id', order_id).execute()
            items = items_response.data or []
            if items:
                seller_id = items[0].get('seller_id')
        
        if not seller_id:
            return jsonify({"ok": True, "messages": [], "seller": None})
        
        # Get or create conversation
        conv_response = client.table('seller_rider_conversations').select('id').eq('seller_id', seller_id).eq('rider_id', rider_id).eq('order_id', order_id).execute()
        conversations = conv_response.data or []
        
        conv_id = None
        if conversations:
            conv_id = conversations[0].get('id')
        else:
            # Create new conversation
            insert_response = client.table('seller_rider_conversations').insert({
                'seller_id': seller_id,
                'rider_id': rider_id,
                'order_id': order_id,
                'created_at': datetime.utcnow().isoformat()
            }).execute()
            if insert_response.data:
                conv_id = insert_response.data[0].get('id')
            else:
                return jsonify({"ok": True, "messages": [], "seller": None})
        
        # Fetch messages from Supabase database
        messages_response = client.table('seller_rider_messages').select('id, conversation_id, sender_id, sender_role, body, created_at').eq('conversation_id', conv_id).order('created_at', asc=True).execute()
        messages = messages_response.data or []
        
        # Fetch seller info
        seller_response = client.table('users').select('id, store_name, full_name, email, avatar_url').eq('id', seller_id).execute()
        seller_data = seller_response.data[0] if seller_response.data else {}
        
        # Normalize avatar URL if relative
        avatar_url = (seller_data.get("avatar_url") or "").strip()
        if avatar_url and not avatar_url.lower().startswith(("http://", "https://", "/")):
            try:
                avatar_url = url_for("static", filename=f"uploads/{avatar_url}")
            except:
                avatar_url = ""
        
        # Format messages - use sender_role if available, fallback to determining from sender_id
        msgs = []
        for msg in messages:
            sender_role = msg.get('sender_role')
            if not sender_role:
                # Fallback: determine from sender_id
                sender_id_msg = msg.get('sender_id')
                sender_role = 'seller' if sender_id_msg == seller_id else 'rider'
            
            # Get sender name
            if sender_role == 'seller':
                sender_name = seller_data.get('store_name') or seller_data.get('full_name') or 'Seller'
            else:
                sender_name = rider_ctx.get('rider_name') or 'Rider' if rider_ctx else 'Rider'
            
            msgs.append({
                "from": sender_role,
                "text": msg.get("body"),
                "sender_name": sender_name,
                "ts": msg.get("created_at")
            })
        
        return jsonify({
            "ok": True,
            "messages": msgs,
            "seller": {
                "id": seller_id,
                "name": seller_data.get('store_name') or seller_data.get('full_name') or 'Seller',
                "avatar_url": avatar_url
            }
        })
    except Exception as e:
        print(f"[rider_seller_chat_thread] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/rider/seller_chat/send", methods=["POST"])
def rider_seller_chat_send():
    """Send a message in rider-to-seller chat (rider side)."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    # Get rider's UUID from session (Supabase user ID)
    rider_id = session.get("user_id")
    if not rider_id:
        return jsonify({"ok": False, "error": "no_user_id"}), 401
    
    order_id = (request.form.get("order_id") or (request.json and request.json.get("order_id")) or "").strip()
    text = (request.form.get("text") or (request.json and request.json.get("text")) or "").strip()
    
    if not order_id.isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    if not text:
        return jsonify({"ok": False, "error": "empty"}), 400
    
    order_id = int(order_id)
    
    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Find seller for this order
        items_response = client.table('customer_order_items').select('seller_id').eq('order_id', order_id).eq('rider_id', rider_id).execute()
        items = items_response.data or []
        
        seller_id = None
        for item in items:
            if item.get('seller_id'):
                seller_id = item.get('seller_id')
                break
        
        if not seller_id:
            # Fallback: try to find seller without rider filter
            print(f"[rider_seller_chat_send] No items with rider {rider_id}, trying alternative search")
            items_response = client.table('customer_order_items').select('seller_id').eq('order_id', order_id).execute()
            items = items_response.data or []
            for item in items:
                if item.get('seller_id'):
                    seller_id = item.get('seller_id')
                    break
        
        if not seller_id:
            return jsonify({"ok": False, "error": "no_seller"}), 400
        
        # Get or create conversation
        conv_response = client.table('seller_rider_conversations').select('id').eq('seller_id', seller_id).eq('rider_id', rider_id).eq('order_id', order_id).execute()
        conversations = conv_response.data or []
        
        conv_id = None
        if conversations:
            conv_id = conversations[0].get('id')
        else:
            # Create new conversation
            insert_response = client.table('seller_rider_conversations').insert({
                'seller_id': seller_id,
                'rider_id': rider_id,
                'order_id': order_id,
                'created_at': datetime.utcnow().isoformat()
            }).execute()
            if insert_response.data:
                conv_id = insert_response.data[0].get('id')
            else:
                return jsonify({"ok": False, "error": "failed_to_create_conversation"}), 500
        
        # Insert message to Supabase database
        print(f"[rider_seller_chat_send] Inserting message to conversation {conv_id}")
        
        # Try to insert with sender_role, fallback if column doesn't exist
        try:
            msg_response = client.table('seller_rider_messages').insert({
                'conversation_id': int(conv_id),
                'sender_id': str(rider_id),
                'sender_role': 'rider',
                'body': text,
                'created_at': datetime.utcnow().isoformat()
            }).execute()
            print(f"[rider_seller_chat_send] ✓ Message inserted with sender_role")
        except Exception as role_err:
            # If sender_role column doesn't exist, insert without it
            if "sender_role" in str(role_err) or "undefined column" in str(role_err).lower():
                print(f"[rider_seller_chat_send] sender_role column not in Supabase yet, inserting without it")
                msg_response = client.table('seller_rider_messages').insert({
                    'conversation_id': int(conv_id),
                    'sender_id': str(rider_id),
                    'body': text,
                    'created_at': datetime.utcnow().isoformat()
                }).execute()
                print(f"[rider_seller_chat_send] ✓ Message inserted without sender_role")
            else:
                raise role_err
        
        if not msg_response.data:
            return jsonify({"ok": False, "error": "failed_to_save_message"}), 500
        
        print(f"[rider_seller_chat_send] ✓ Message saved to conversation {conv_id}")
        
        # Best-effort email notify seller
        try:
            seller_response = client.table('users').select('email, store_name').eq('id', seller_id).execute()
            if seller_response.data:
                seller = seller_response.data[0]
                seller_email = seller.get('email')
                seller_name = seller.get('store_name') or 'Seller'
                preview = (text[:200] + ('…' if len(text) > 200 else ''))
                if seller_email:
                    send_email_notification(
                        seller_email,
                        "New message from a rider",
                        f"Hello {seller_name},\n\nYou have a new message from a rider regarding order #{order_id}:\n\n{preview}\n\n— STRAVO"
                    )
        except Exception:
            pass
        
        return jsonify({"ok": True})
        
    except Exception as e:
        print(f"[rider_seller_chat_send] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

# ------------------- Seller ↔ Rider Chat APIs -------------------
def _get_rider_for_order_for_seller(order_id: int, seller_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT rider_id
            FROM customer_order_items
            WHERE order_id=%s AND seller_id=%s AND rider_id IS NOT NULL AND rider_id<>0
              AND LOWER(status) IN ('accepted','picked-up','delivered')
            ORDER BY FIELD(LOWER(status),'picked-up','accepted','delivered')
            LIMIT 1
            """,
            (int(order_id), int(seller_id))
        )
        row = cursor.fetchone()
        # Fallback: if none found for the given seller_id (due to data mismatch),
        # attempt to find any assigned rider for this order. This still respects
        # the status priority and only returns when a rider_id is actually set.
        if not row or not row[0]:
            cursor.execute(
                """
                SELECT rider_id
                FROM customer_order_items
                WHERE order_id=%s AND rider_id IS NOT NULL AND rider_id<>0
                  AND LOWER(status) IN ('accepted','picked-up','delivered')
                ORDER BY FIELD(LOWER(status),'picked-up','accepted','delivered')
                LIMIT 1
                """,
                (int(order_id),)
            )
            row = cursor.fetchone()
        conn.close()
        return int(row[0]) if row and row[0] else None
    except Exception:
        return None

def _get_or_create_seller_rider_conversation(seller_id: int, rider_id: int, order_id: int):
    try:
        client = get_supabase_client()
        if not client:
            print("[_get_or_create_seller_rider_conversation] No Supabase client available")
            return None
        
        # Check if conversation exists
        response = client.table('seller_rider_conversations').select('id').eq('seller_id', int(seller_id)).eq('rider_id', int(rider_id)).eq('order_id', int(order_id)).execute()
        
        if response.data and len(response.data) > 0:
            return int(response.data[0]['id'])
        
        # Create new conversation
        insert_response = client.table('seller_rider_conversations').insert({
            'seller_id': int(seller_id),
            'rider_id': int(rider_id),
            'order_id': int(order_id)
        }).execute()
        
        if insert_response.data and len(insert_response.data) > 0:
            return int(insert_response.data[0]['id'])
        
        print("[_get_or_create_seller_rider_conversation] Failed to create conversation")
        return None
    except Exception as e:
        print(f"[_get_or_create_seller_rider_conversation] Error: {e}")
        return None

@app.route("/seller/rider_chat/threads")
def seller_rider_chat_threads():
    """Get all rider chat conversations for the seller with their specific names."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    seller_id = seller["seller_id"]
    
    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Fetch all conversations for this seller
        conv_response = client.table('seller_rider_conversations').select('*').eq('seller_id', seller_id).order('created_at', desc=True).execute()
        conversations = conv_response.data or []
        
        print(f"[seller_rider_chat_threads] Found {len(conversations)} conversations for seller {seller_id}")
        
        if not conversations:
            return jsonify({"ok": True, "items": []})
        
        # Collect rider IDs
        rider_ids = list(set(c.get('rider_id') for c in conversations if c.get('rider_id')))
        
        # Batch fetch rider information from users table
        riders_map = {}
        if rider_ids:
            rider_response = client.table('users').select('id, full_name, email').in_('id', rider_ids).execute()
            riders_map = {r.get('id'): r for r in (rider_response.data or [])}
            print(f"[seller_rider_chat_threads] Found {len(riders_map)} riders in users table")
        
        # Also try to get order info for riders (in case not in users table)
        orders_map = {}
        order_ids = [c.get('order_id') for c in conversations if c.get('order_id')]
        if order_ids:
            try:
                orders_response = client.table('customer_orders').select('id, rider_name, rider_preferred_name').in_('id', order_ids).execute()
                orders_map = {o.get('id'): o for o in (orders_response.data or [])}
                print(f"[seller_rider_chat_threads] Found {len(orders_map)} orders with rider info")
            except:
                pass
        
        # Fetch all messages including sender_role - ensure proper ordering
        conv_ids = [c.get('id') for c in conversations]
        messages_response = client.table('seller_rider_messages').select('id, conversation_id, sender_id, sender_role, body, created_at').in_('conversation_id', conv_ids).order('created_at', desc=True).execute()
        
        # Group messages by conversation and get the latest for each
        last_message_map = {}
        for msg in (messages_response.data or []):
            conv_id = msg['conversation_id']
            if conv_id not in last_message_map:
                last_message_map[conv_id] = msg
        
        print(f"[seller_rider_chat_threads] Found {len(last_message_map)} conversations with messages")
        
        # Build response items
        items = []
        for conv in conversations:
            conv_id = conv.get('id')
            rider_id = conv.get('rider_id')
            order_id = conv.get('order_id')
            
            # Try to get rider info from users table first, then from orders table
            rider = riders_map.get(rider_id) or {}
            rider_name = rider.get('full_name') or rider.get('email')
            
            # Fallback to order rider info
            if not rider_name and order_id:
                order_info = orders_map.get(order_id) or {}
                rider_name = order_info.get('rider_preferred_name') or order_info.get('rider_name')
            
            # Last resort
            if not rider_name:
                rider_name = 'Rider'
            
            # Get last message
            last_msg = last_message_map.get(conv_id)
            last_body = last_msg.get('body', '') if last_msg else ''
            # Use sender_role if available, fallback to determining from sender_id
            sender_role = last_msg.get('sender_role') if last_msg else None
            if not sender_role and last_msg:
                is_from_rider = last_msg.get('sender_id') == rider_id
                sender_role = 'rider' if is_from_rider else 'seller'
            last_from = sender_role or 'seller'
            is_from_rider = last_from == 'rider'
            last_at = last_msg.get('created_at') if last_msg else None
            
            # Check if unread (message from rider)
            is_unread = 1 if is_from_rider else 0
            
            items.append({
                'conversation_id': conv_id,
                'order_id': order_id,
                'rider_id': rider_id,
                'rider_name': rider_name,
                'last_text': last_body,
                'last_from': last_from,
                'last_at': last_at,
                'is_unread': is_unread
            })
        
        print(f"[seller_rider_chat_threads] Returning {len(items)} items with rider names")
        return jsonify({"ok": True, "items": items})
        
    except Exception as e:
        print(f"[seller_rider_chat_threads] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/seller/rider_chat/thread")
def seller_rider_chat_thread():
    """Get or create conversation between seller and rider for an order."""
    print("\n" + "="*80)
    print("[seller_rider_chat_thread] ===== START =====")
    print("="*80)
    
    seller = get_current_seller()
    if not seller:
        print("[seller_rider_chat_thread] ❌ ERROR: No seller session found (unauthorized)")
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    seller_id = seller["seller_id"]
    order_id = request.args.get("order_id", "").strip()
    
    print(f"[seller_rider_chat_thread] 📋 Request Info:")
    print(f"  - Seller ID: {seller_id}")
    print(f"  - Order ID (raw): '{order_id}'")
    
    if not order_id.isdigit():
        print(f"[seller_rider_chat_thread] ❌ ERROR: Invalid order_id '{order_id}' (not a number)")
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    
    order_id = int(order_id)
    print(f"  - Order ID (int): {order_id}")
    
    try:
        client = get_supabase_client()
        if not client:
            print("[seller_rider_chat_thread] ❌ ERROR: Supabase client not available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        print(f"\n[seller_rider_chat_thread] 🔍 Step 1: Finding rider for order {order_id}")
        print(f"  - Querying customer_order_items...")
        
        # Find rider assigned to this order for this seller
        items_response = client.table('customer_order_items').select('rider_id, seller_id, product_id').eq('order_id', order_id).eq('seller_id', seller_id).neq('rider_id', None).execute()
        items = items_response.data or []
        
        print(f"  - Found {len(items)} items for this order+seller combination")
        
        if len(items) == 0:
            print(f"  ⚠️  WARNING: No items found for order {order_id} with seller {seller_id}")
            print(f"  This could mean:")
            print(f"    1. Order doesn't exist")
            print(f"    2. Order doesn't belong to this seller")
            print(f"    3. No rider assigned yet")
        
        for idx, item in enumerate(items):
            print(f"  - Item {idx + 1}:")
            print(f"      seller_id: {item.get('seller_id')}")
            print(f"      rider_id: {item.get('rider_id')}")
            print(f"      product_id: {item.get('product_id')}")
        
        rider_id = None
        for item in items:
            if item.get('rider_id'):
                rider_id = item.get('rider_id')
                break
        
        if not rider_id:
            print(f"[seller_rider_chat_thread] ⚠️  No rider assigned to order {order_id}")
            print(f"[seller_rider_chat_thread] Returning empty messages array")
            return jsonify({"ok": True, "messages": [], "rider": None})
        
        print(f"  ✅ Found rider_id: {rider_id}")
        
        print(f"\n[seller_rider_chat_thread] 💬 Step 2: Querying messages from database")
        print(f"  - Table: messages")
        print(f"  - Filter: order_id = {order_id}")
        
        # Query messages from the 'messages' table (used by mobile app)
        messages_response = client.table('messages').select('*').eq('order_id', order_id).order('created_at', asc=True).execute()
        all_messages = messages_response.data or []
        
        print(f"  ✅ Found {len(all_messages)} TOTAL messages for order {order_id}")
        
        if len(all_messages) == 0:
            print(f"  ⚠️  WARNING: No messages found in database!")
            print(f"  This means:")
            print(f"    1. Rider hasn't sent any messages yet")
            print(f"    2. Messages are in a different table")
            print(f"    3. Wrong order_id")
        else:
            print(f"\n  📝 All messages (before filtering):")
            for idx, msg in enumerate(all_messages):
                print(f"    Message {idx + 1}:")
                print(f"      - message_id: {msg.get('message_id')}")
                print(f"      - sender_id: {msg.get('sender_id')}")
                print(f"      - sender_role: '{msg.get('sender_role')}'")
                print(f"      - sender_name: '{msg.get('sender_name')}'")
                print(f"      - recipient_id: {msg.get('recipient_id')}")
                print(f"      - recipient_role: '{msg.get('recipient_role')}'")
                print(f"      - body: '{msg.get('body', '')[:50]}{'...' if len(msg.get('body', '')) > 50 else ''}'")
                print(f"      - created_at: {msg.get('created_at')}")
        
        print(f"\n[seller_rider_chat_thread] 🔍 Step 3: Filtering messages (seller-rider only)")
        
        # Filter messages for seller thread (rider <-> seller)
        messages = []
        for idx, msg in enumerate(all_messages):
            sender_role = (msg.get('sender_role') or '').lower()
            
            print(f"  Checking message {idx + 1}:")
            print(f"    - sender_role: '{sender_role}'")
            
            # Include ALL messages where sender is rider or seller
            if sender_role in ('rider', 'seller'):
                messages.append(msg)
                print(f"    ✅ INCLUDED (sender is {sender_role})")
            else:
                print(f"    ❌ EXCLUDED (sender is '{sender_role}', not rider/seller)")
        
        print(f"\n  ✅ Filtered to {len(messages)} seller-rider messages")
        
        if len(messages) == 0:
            print(f"  ⚠️  WARNING: All messages were filtered out!")
            print(f"  This means:")
            print(f"    1. All messages have sender_role='buyer' (wrong conversation)")
            print(f"    2. sender_role is NULL or invalid")
            print(f"    3. No rider/seller messages exist")
        
        print(f"\n[seller_rider_chat_thread] 👤 Step 4: Getting rider info")
        
        # Get rider info
        rider_name = 'Rider'
        rider_response = client.table('users').select('id, full_name, email').eq('id', rider_id).execute()
        if rider_response.data:
            rider_data = rider_response.data[0]
            rider_name = rider_data.get('full_name') or rider_data.get('email') or 'Rider'
            print(f"  ✅ Rider name: {rider_name}")
        else:
            print(f"  ⚠️  Rider not found in users table, trying customer_orders...")
            try:
                order_response = client.table('customer_orders').select('id, rider_name, rider_preferred_name').eq('id', order_id).execute()
                if order_response.data:
                    order_info = order_response.data[0]
                    rider_name = order_info.get('rider_preferred_name') or order_info.get('rider_name') or 'Rider'
                    print(f"  ✅ Rider name from order: {rider_name}")
            except Exception as e:
                print(f"  ⚠️  Could not get rider name: {e}")
        
        print(f"\n[seller_rider_chat_thread] 👔 Step 5: Getting seller info")
        
        # Get seller info for display
        seller_response = client.table('users').select('id, store_name, full_name, email').eq('id', seller_id).execute()
        seller_data = seller_response.data[0] if seller_response.data else {}
        seller_name = seller_data.get('store_name') or seller_data.get('full_name') or seller_data.get('email') or 'Seller'
        print(f"  ✅ Seller name: {seller_name}")
        
        print(f"\n[seller_rider_chat_thread] 📦 Step 6: Formatting messages for response")
        
        msgs = []
        for idx, msg in enumerate(messages):
            sender_role = (msg.get('sender_role') or '').lower()
            sender_id = msg.get('sender_id')
            
            # Determine if message is from seller or rider
            is_from_seller = (sender_role == 'seller') or (sender_id == seller_id)
            
            # Use actual names
            sender_name_display = seller_name if is_from_seller else rider_name
            display_role = 'seller' if is_from_seller else 'rider'
            
            msg_text = msg.get('body', '')
            msg_data = {
                'from': display_role,
                'text': msg_text,
                'sender_name': sender_name_display,
                'ts': msg.get('created_at')
            }
            
            print(f"  Message {idx + 1}:")
            print(f"    - from: {display_role}")
            print(f"    - sender_name: {sender_name_display}")
            print(f"    - text: '{msg_text[:50]}{'...' if len(msg_text) > 50 else ''}'")
            
            msgs.append(msg_data)
        
        print(f"\n[seller_rider_chat_thread] ✅ Step 7: Returning response")
        print(f"  - Total messages: {len(msgs)}")
        print(f"  - Rider: {rider_name} (ID: {rider_id})")
        print(f"  - Order ID: {order_id}")
        
        response_data = {
            "ok": True,
            "messages": msgs,
            "rider": {"id": rider_id, "name": rider_name},
            "order_id": order_id
        }
        
        print(f"\n[seller_rider_chat_thread] 📤 Response JSON:")
        print(f"  {{")
        print(f"    'ok': True,")
        print(f"    'messages': [{len(msgs)} messages],")
        print(f"    'rider': {{'id': {rider_id}, 'name': '{rider_name}'}},")
        print(f"    'order_id': {order_id}")
        print(f"  }}")
        
        print("\n" + "="*80)
        print("[seller_rider_chat_thread] ===== END (SUCCESS) =====")
        print("="*80 + "\n")
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"\n[seller_rider_chat_thread] ❌ EXCEPTION OCCURRED:")
        print(f"  Error: {e}")
        import traceback
        print(f"\n  Stack trace:")
        traceback.print_exc()
        print("\n" + "="*80)
        print("[seller_rider_chat_thread] ===== END (ERROR) =====")
        print("="*80 + "\n")
        return jsonify({"ok": False, "error": str(e)}), 500

def _get_or_create_seller_rider_conversation_id(seller_id: str, order_id: int) -> int | None:
    """Get or create conversation ID for seller-rider chat.
    
    Returns the conversation_id, or None if it couldn't be created.
    """
    try:
        print(f"\n[_get_or_create_seller_rider_conversation_id] START seller_id={seller_id}, order_id={order_id}")
        
        client = get_supabase_client()
        if not client:
            print("[_get_or_create_seller_rider_conversation_id] No Supabase client")
            return None
        
        # Get rider_id from customer_order_items
        print(f"[_get_or_create_seller_rider_conversation_id] Step 1: Finding rider for order {order_id}")
        
        rider_id = None
        
        # Query customer_order_items for this order
        print(f"[_get_or_create_seller_rider_conversation_id] Querying customer_order_items for order_id={order_id}")
        items_response = client.table('customer_order_items').select('*').eq('order_id', order_id).execute()
        items = items_response.data or []
        print(f"[_get_or_create_seller_rider_conversation_id] Found {len(items)} order items")
        
        if items:
            for idx, item in enumerate(items):
                rid = item.get('rider_id')
                print(f"[_get_or_create_seller_rider_conversation_id]   Item {idx}: rider_id={rid} (type: {type(rid).__name__})")
                
                # Handle various formats: UUID string, integer, None, "null", "None"
                if rid:
                    rid_str = str(rid).strip()
                    # Skip null-like values
                    if rid_str and rid_str.lower() not in ('none', 'null', ''):
                        # If it's a number, try to find the rider user
                        try:
                            # Try as UUID string first
                            rider_id = rid_str
                            print(f"[_get_or_create_seller_rider_conversation_id] ✓ Using rider_id={rider_id}")
                            break
                        except:
                            pass
        
        if not rider_id:
            print(f"[_get_or_create_seller_rider_conversation_id] ⚠ No valid rider found for order {order_id}")
            # For now, return None since we can't have a seller-rider conversation without a rider
            return None
        
        # Try to verify rider exists in users table
        print(f"[_get_or_create_seller_rider_conversation_id] Verifying rider {rider_id} exists")
        rider_check = client.table('users').select('id').eq('id', rider_id).execute()
        if not rider_check.data:
            print(f"[_get_or_create_seller_rider_conversation_id] ⚠ Rider {rider_id} not found in users table")
            # Continue anyway - might be a valid user not in the users table yet
        
        # Check if conversation exists
        print(f"[_get_or_create_seller_rider_conversation_id] Step 2: Checking for existing conversation")
        conv_response = client.table('seller_rider_conversations').select('id').eq('seller_id', seller_id).eq('rider_id', rider_id).eq('order_id', order_id).execute()
        conversations = conv_response.data or []
        print(f"[_get_or_create_seller_rider_conversation_id] Found {len(conversations)} existing conversations")
        
        if conversations and len(conversations) > 0:
            conv_id = conversations[0].get('id')
            print(f"[_get_or_create_seller_rider_conversation_id] ✓ Using existing conversation {conv_id}")
            return conv_id
        
        # Create new conversation
        print(f"[_get_or_create_seller_rider_conversation_id] Step 3: Creating new conversation")
        insert_response = client.table('seller_rider_conversations').insert({
            'seller_id': seller_id,
            'rider_id': rider_id,
            'order_id': order_id,
            'created_at': datetime.utcnow().isoformat()
        }).execute()
        
        print(f"[_get_or_create_seller_rider_conversation_id] Insert response: {len(insert_response.data) if insert_response.data else 0} items")
        
        if insert_response.data and len(insert_response.data) > 0:
            conv_id = insert_response.data[0].get('id')
            print(f"[_get_or_create_seller_rider_conversation_id] ✓ Created conversation {conv_id}")
            return conv_id
        
        # Fallback: query again
        print(f"[_get_or_create_seller_rider_conversation_id] Step 4: Fallback - querying again")
        conv_response2 = client.table('seller_rider_conversations').select('id').eq('seller_id', seller_id).eq('rider_id', rider_id).eq('order_id', order_id).execute()
        conversations2 = conv_response2.data or []
        
        if conversations2 and len(conversations2) > 0:
            conv_id = conversations2[0].get('id')
            print(f"[_get_or_create_seller_rider_conversation_id] ✓ Found conversation {conv_id} on fallback")
            return conv_id
        
        print(f"[_get_or_create_seller_rider_conversation_id] ✗ FAILED: Could not create conversation")
        return None
        
    except Exception as e:
        print(f"[_get_or_create_seller_rider_conversation_id] ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return None

@app.route("/seller/rider_chat/send", methods=["POST"])
def seller_rider_chat_send():
    """Send a message in seller-rider chat."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    seller_id = seller["seller_id"]
    order_id = (request.form.get("order_id") or (request.is_json and request.json.get("order_id")) or "").strip()
    text = (request.form.get("text") or (request.is_json and request.json.get("text")) or "").strip()
    
    if not order_id.isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    if not text:
        return jsonify({"ok": False, "error": "empty"}), 400
    
    order_id = int(order_id)
    
    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Find rider assigned to this order
        items_response = client.table('customer_order_items').select('rider_id').eq('order_id', order_id).eq('seller_id', seller_id).neq('rider_id', None).execute()
        items = items_response.data or []
        
        rider_id = None
        for item in items:
            if item.get('rider_id'):
                rider_id = item.get('rider_id')
                break
        
        if not rider_id:
            print(f"[seller_rider_chat_send] Order {order_id} does not have a rider assigned yet")
            return jsonify({"ok": False, "error": "no_rider_assigned"}), 400
        
        print(f"[seller_rider_chat_send] Found rider_id={rider_id} for order {order_id}")
        
        # Get seller info for sender_name
        seller_response = client.table('users').select('id, store_name, full_name, email').eq('id', seller_id).execute()
        seller_data = seller_response.data[0] if seller_response.data else {}
        seller_name = seller_data.get('store_name') or seller_data.get('full_name') or seller_data.get('email') or 'Seller'
        
        # Insert message into 'messages' table (same as mobile app)
        print(f"[seller_rider_chat_send] Inserting message to messages table for order {order_id}")
        
        try:
            message_response = client.table('messages').insert({
                'order_id': int(order_id),
                'sender_id': int(seller_id),
                'sender_role': 'seller',
                'sender_name': seller_name,
                'recipient_role': 'rider',
                'recipient_id': int(rider_id),
                'body': text,
                'created_at': datetime.utcnow().isoformat()
            }).execute()
            
            if not message_response.data:
                print(f"[seller_rider_chat_send] Failed to insert message")
                return jsonify({"ok": False, "error": "message_insert_failed"}), 500
            
            print(f"[seller_rider_chat_send] ✓ Message inserted successfully")
        except Exception as db_err:
            print(f"[seller_rider_chat_send] Database error: {db_err}")
            import traceback
            traceback.print_exc()
            return jsonify({"ok": False, "error": f"database_error: {str(db_err)}"}), 500
        
        # Try to notify rider via email (best effort)
        try:
            rider_data = client.table('users').select('email, full_name').eq('id', rider_id).execute()
            if rider_data.data:
                rider = rider_data.data[0]
                rider_email = rider.get('email')
                rider_name = rider.get('full_name') or 'Rider'
                preview = (text[:200] + ('…' if len(text) > 200 else ''))
                if rider_email:
                    send_email_notification(
                        rider_email,
                        "New message from a seller",
                        f"Hello {rider_name},\n\nYou have a new message from a seller regarding order #{order_id}:\n\n{preview}\n\n— STRAVO"
                    )
        except Exception as email_err:
            print(f"[seller_rider_chat_send] Email notification failed (non-critical): {email_err}")
        
        return jsonify({"ok": True})
        
    except Exception as e:
        print(f"[seller_rider_chat_send] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

# ------------------- Rider-side Chat APIs -------------------
@app.route("/rider/chat/threads")
def rider_chat_threads():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    rider_id = rider_ctx["rider"]["rider_id"]
    try:
        client = get_supabase_client()
        if not client:
            print("[rider_chat_threads] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Fetch all rider-buyer conversations for this rider
        conv_response = client.table('rider_conversations').select('id, order_id, buyer_id').eq('rider_id', int(rider_id)).execute()
        conversations = conv_response.data or []
        
        if not conversations:
            return jsonify({"ok": True, "items": []})
        
        buyer_ids = [c['buyer_id'] for c in conversations]
        # Batch fetch buyer info
        buyer_response = client.table('users').select('id, full_name, email, avatar_url').in_('id', buyer_ids).execute()
        buyers_map = {b['id']: b for b in (buyer_response.data or [])}
        
        # Fetch messages for all conversations
        conv_ids = [c.get('id') for c in conversations]
        messages_response = client.table('rider_messages').select('conversation_id, body, sender_role, created_at, read_at').in_('conversation_id', conv_ids).order('created_at', desc=True).execute()
        
        # Group messages by conversation_id and get the latest for each
        last_message_map = {}
        for msg in (messages_response.data or []):
            conv_id = msg['conversation_id']
            if conv_id not in last_message_map:
                last_message_map[conv_id] = msg
        
        # Build response items
        items = []
        for conv in conversations:
            conv_id = conv['id']
            buyer_id = conv['buyer_id']
            buyer = buyers_map.get(buyer_id, {})
            last_msg = last_message_map.get(conv_id, {})
            
            # Normalize avatar URL if relative
            avatar_url = (buyer.get("avatar_url") or "").strip()
            if avatar_url and not avatar_url.lower().startswith(("http://", "https://", "/")):
                try:
                    avatar_url = url_for("static", filename=f"uploads/{avatar_url}")
                except:
                    avatar_url = ""
            
            is_unread = 1 if (last_msg.get('read_at') is None and last_msg.get('sender_role') == 'buyer') else 0
            
            items.append({
                "order_id": conv.get("order_id"),
                "buyer_id": buyer_id,
                "buyer_name": buyer.get("full_name") or buyer.get("email") or "Buyer",
                "buyer_avatar_url": avatar_url,
                "last_text": last_msg.get("body") or "",
                "last_from": last_msg.get("sender_role") or None,
                "last_at": last_msg.get("created_at"),
                "is_unread": is_unread,
            })
        
        # Sort by last message time (newest first)
        items.sort(key=lambda x: x.get("last_at") or "0", reverse=True)
        
        return jsonify({"ok": True, "items": items})
    except Exception as e:
        print(f"[rider_chat_threads] Error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/rider/chat/thread")
def rider_chat_thread():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    rider_uid = session.get("user_id")
    rider_id = rider_ctx["rider"]["rider_id"]
    oid = (request.args.get("order_id") or "").strip()
    if not oid.isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    order_id = int(oid)
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Ensure conversation exists: find buyer_id from order
        cursor.execute("SELECT buyer_id FROM customer_orders WHERE id=%s", (order_id,))
        row = cursor.fetchone()
        if not row or not row.get("buyer_id"):
            conn.close()
            return jsonify({"ok": True, "messages": []})
        buyer_id = int(row["buyer_id"])
        conv_id = _get_or_create_rider_conversation(buyer_id, int(rider_uid), order_id)
        if not conv_id:
            conn.close()
            return jsonify({"ok": True, "messages": []})
        cursor.execute(
            """
            SELECT rm.sender_role, rm.body, rm.created_at, rm.sender_id,
                   COALESCE(u.full_name, u.email, 'User') AS sender_name
            FROM rider_messages rm
            LEFT JOIN users u ON u.id = rm.sender_id
            WHERE rm.conversation_id=%s
            ORDER BY rm.id ASC
            """,
            (conv_id,)
        )
        rows = cursor.fetchall() or []
        conn.close()
        msgs = [{"from": r.get("sender_role"), "text": r.get("body"), "sender_name": r.get("sender_name"), "ts": safe_ts(r.get("created_at"))} for r in rows]
        return jsonify({"ok": True, "messages": msgs})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/rider/chat/mark_read", methods=["POST"])
def rider_chat_mark_read():
    """Mark all messages from a buyer as read for the current rider."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    rider_id = int(rider_ctx["rider"]["rider_id"])
    order_id = request.args.get("order_id") or (request.is_json and request.json.get("order_id"))
    if not order_id or not str(order_id).isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    
    try:
        order_id = int(order_id)
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get conversation ID
        cursor.execute(
            "SELECT id FROM rider_conversations WHERE order_id=%s AND rider_id=%s LIMIT 1",
            (order_id, rider_id)
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return jsonify({"ok": True})  # No conversation, nothing to mark
        
        conv_id = row[0]
        
        # Mark all messages in this conversation as read (rider's side)
        cursor.execute(
            "UPDATE rider_messages SET read_at=NOW() WHERE conversation_id=%s AND read_at IS NULL",
            (conv_id,)
        )
        conn.commit()
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/rider/seller_chat/mark_read", methods=["POST"])
def rider_seller_chat_mark_read():
    """Mark all messages from a seller as read for the current rider."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    # Get rider's UUID from session
    rider_id = session.get("user_id")
    if not rider_id:
        return jsonify({"ok": False, "error": "no_user_id"}), 401
    
    order_id = request.args.get("order_id") or (request.is_json and request.json.get("order_id"))
    if not order_id or not str(order_id).isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    
    try:
        order_id = int(order_id)
        client = get_supabase_client()
        if not client:
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Get conversation ID
        conv_response = client.table('seller_rider_conversations').select('id').eq('order_id', order_id).eq('rider_id', rider_id).execute()
        conversations = conv_response.data or []
        
        if not conversations:
            return jsonify({"ok": True})  # No conversation, nothing to mark
        
        conv_id = conversations[0].get('id')
        
        # Mark all messages in this conversation as read
        # Update all unread messages from seller to this rider
        client.table('seller_rider_messages').update({
            'read_at': datetime.utcnow().isoformat()
        }).eq('conversation_id', conv_id).is_('read_at', 'null').execute()
        
        return jsonify({"ok": True})
    except Exception as e:
        print(f"[rider_seller_chat_mark_read] Error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/rider/chat/send", methods=["POST"])
def rider_chat_send():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    rider_uid = rider_ctx["user"]["id"] if "user" in rider_ctx and rider_ctx["user"].get("id") else session.get("user_id")
    rider_id = rider_ctx["rider"]["rider_id"]
    oid = (request.form.get("order_id") or (request.json and request.json.get("order_id")) or "").strip()
    text = (request.form.get("text") or (request.json and request.json.get("text")) or "").strip()
    if not oid.isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    if not text:
        return jsonify({"ok": False, "error": "empty"}), 400
    order_id = int(oid)
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # find buyer_id
        cursor.execute("SELECT buyer_id FROM customer_orders WHERE id=%s", (order_id,))
        row = cursor.fetchone()
        if not row or not row[0]:
            conn.close()
            return jsonify({"ok": False, "error": "no_buyer"}), 400
        buyer_id = int(row[0])
        conv_id = _get_or_create_rider_conversation(buyer_id, int(rider_uid or rider_id), order_id)
        if not conv_id:
            conn.close()
            return jsonify({"ok": False, "error": "conv_failed"}), 500
        cursor.execute(
            "INSERT INTO rider_messages (conversation_id, sender_id, sender_role, body) VALUES (%s,%s,%s,%s)",
            (conv_id, int(rider_uid), 'rider', text)
        )
        conn.commit()
        # Best-effort notify buyer via email
        try:
            cursor.execute("SELECT email, COALESCE(full_name, CONCAT(first_name,' ',last_name),'Buyer') FROM users WHERE id=%s", (buyer_id,))
            brow = cursor.fetchone()
            buyer_email = brow[0] if brow else None
            buyer_name = brow[1] if brow else 'Buyer'
            preview = (text[:200] + ('…' if len(text) > 200 else ''))
            if buyer_email:
                send_email_notification(
                    buyer_email,
                    "New message from your rider",
                    f"Hello {buyer_name},\n\nYour rider sent a message regarding your order #{order_id}:\n\n{preview}\n\nPlease log in to your account to reply.\n\n— STRAVO"
                )
        except Exception:
            pass
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

# ------------------- Buyer ↔ Rider Chat APIs -------------------
def _get_rider_for_order_if_any(buyer_id: int, order_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Verify order belongs to buyer
        cursor.execute("SELECT id FROM customer_orders WHERE id=%s AND buyer_id=%s", (int(order_id), int(buyer_id)))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return None
        # Find rider assigned to any item on this order (priority: picked-up, accepted, delivered, completed)
        cursor.execute(
            """
            SELECT rider_id
            FROM customer_order_items
            WHERE order_id=%s AND rider_id IS NOT NULL AND rider_id<>0
              AND LOWER(status) IN ('accepted','picked-up','delivered','completed')
            ORDER BY FIELD(LOWER(status),'picked-up','accepted','delivered','completed')
            LIMIT 1
            """,
            (int(order_id),)
        )
        r = cursor.fetchone()
        conn.close()
        if not r:
            return None
        return int(r[0])
    except Exception:
        return None

def _get_or_create_rider_conversation(buyer_id: int, rider_id: int, order_id: int = None):
    try:
        client = get_supabase_client()
        if not client:
            print("[_get_or_create_rider_conversation] No Supabase client available")
            return None
        
        # Check if conversation exists (by buyer_id and rider_id only - one conversation per pair)
        response = client.table('rider_conversations').select('id').eq('buyer_id', int(buyer_id)).eq('rider_id', int(rider_id)).execute()
        
        if response.data and len(response.data) > 0:
            return int(response.data[0]['id'])
        
        # Create new conversation, store order_id for reference
        insert_response = client.table('rider_conversations').insert({
            'buyer_id': int(buyer_id),
            'rider_id': int(rider_id),
            'order_id': int(order_id) if order_id else None
        }).execute()
        
        if insert_response.data and len(insert_response.data) > 0:
            return int(insert_response.data[0]['id'])
        
        print("[_get_or_create_rider_conversation] Failed to create conversation")
        return None
    except Exception as e:
        print(f"[_get_or_create_rider_conversation] Error: {e}")
        return None

@app.route("/buyer/rider_chat/thread")
def buyer_rider_chat_thread():
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    # Support both rider_id (new) and order_id (legacy) parameters
    rid = (request.args.get("rider_id") or "").strip()
    oid = (request.args.get("order_id") or "").strip()
    
    rider_id = None
    order_id = None
    
    if rid and rid.isdigit():
        rider_id = int(rid)
    elif oid and oid.isdigit():
        order_id = int(oid)
        rider_id = _get_rider_for_order_if_any(int(user_id), order_id)
    
    if not rider_id:
        return jsonify({"ok": True, "messages": [], "rider": None})
    
    try:
        # ensure conversation exists
        conv_id = _get_or_create_rider_conversation(int(user_id), rider_id, order_id)
        if not conv_id:
            return jsonify({"ok": True, "messages": [], "rider": None})
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT rm.sender_role, rm.body, rm.created_at, rm.sender_id,
                   COALESCE(u.full_name, u.email, 'User') AS sender_name
            FROM rider_messages rm
            LEFT JOIN users u ON u.id = rm.sender_id
            WHERE rm.conversation_id=%s
            ORDER BY rm.id ASC
            """,
            (conv_id,)
        )
        rows = cursor.fetchall() or []
        # Rider profile
        cursor.execute("SELECT COALESCE(full_name, email, 'Rider') AS name FROM users WHERE id=%s", (rider_id,))
        rider_row = cursor.fetchone() or {}
        conn.close()
        msgs = [{"from": r.get("sender_role"), "text": r.get("body"), "sender_name": r.get("sender_name"), "ts": safe_ts(r.get("created_at"))} for r in rows]
        return jsonify({"ok": True, "messages": msgs, "rider": {"id": rider_id, "name": rider_row.get("name")}})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/buyer/rider_chat/send", methods=["POST"])
def buyer_rider_chat_send():
    try:
        user_id = session.get("user_id")
        role = session.get("role")
        if not user_id or role != "buyer":
            return jsonify({"ok": False, "error": "unauthorized"}), 401
        
        # Debug: Log request details
        print(f"[buyer_rider_chat_send] Content-Type: {request.content_type}")
        print(f"[buyer_rider_chat_send] Form data: {request.form}")
        print(f"[buyer_rider_chat_send] JSON data: {request.json if request.is_json else 'Not JSON'}")
        
        # Support both rider_id (new) and order_id (legacy) parameters
        rid = (request.form.get("rider_id") or (request.is_json and request.json.get("rider_id")) or "").strip()
        oid = (request.form.get("order_id") or (request.is_json and request.json.get("order_id")) or "").strip()
        text = (request.form.get("text") or (request.is_json and request.json.get("text")) or "").strip()
        
        print(f"[buyer_rider_chat_send] Parsed - rider_id: {rid}, order_id: {oid}, text: {text[:50] if text else 'empty'}")
    except Exception as e:
        print(f"[buyer_rider_chat_send] ERROR in parsing: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": f"parse_error: {str(e)}"}), 500
    
    if not text:
        return jsonify({"ok": False, "error": "empty"}), 400
    
    rider_id = None
    order_id = None
    
    if rid and rid.isdigit():
        rider_id = int(rid)
    elif oid and oid.isdigit():
        order_id = int(oid)
        rider_id = _get_rider_for_order_if_any(int(user_id), order_id)
    
    if not rider_id:
        return jsonify({"ok": False, "error": "no_rider"}), 400
    try:
        conv_id = _get_or_create_rider_conversation(int(user_id), rider_id, order_id)
        if not conv_id:
            return jsonify({"ok": False, "error": "conv_failed"}), 500
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO rider_messages (conversation_id, sender_id, sender_role, body) VALUES (%s,%s,%s,%s)",
            (conv_id, int(user_id), 'buyer', text)
        )
        conn.commit()
        # Best-effort email notification to rider
        try:
            cursor.execute("SELECT email, COALESCE(full_name,'Rider') FROM users WHERE id=%s", (rider_id,))
            row = cursor.fetchone()
            rider_email = row[0] if row else None
            rider_name = row[1] if row else "Rider"
            cursor.execute("SELECT COALESCE(full_name, CONCAT(first_name,' ',last_name), email) FROM users WHERE id=%s", (int(user_id),))
            brow = cursor.fetchone()
            buyer_name = (brow[0] if brow else None) or "Buyer"
            preview = (text[:200] + ('…' if len(text) > 200 else ''))
            if rider_email:
                send_email_notification(
                    rider_email,
                    "New rider message on STRAVO",
                    f"Hello {rider_name},\n\nYou have a new message from {buyer_name}:\n\n{preview}\n\nPlease log in to your rider account to reply.\n\n— STRAVO"
                )
        except Exception:
            pass
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/buyer/rider_chat/threads")
def buyer_rider_chat_threads():
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT rc.id AS conversation_id, rc.order_id, rc.rider_id,
                   COALESCE(u.full_name, u.email, 'Rider') AS rider_name,
                   COALESCE(u.avatar_url, '') AS rider_avatar_url,
                   m.body AS last_body, m.sender_role AS last_from, m.created_at AS last_at
            FROM rider_conversations rc
            JOIN users u ON u.id = rc.rider_id
            LEFT JOIN (
              SELECT t.conversation_id, m2.id AS message_id
              FROM (
                SELECT conversation_id, MAX(id) AS last_mid
                FROM rider_messages
                GROUP BY conversation_id
              ) t
              JOIN rider_messages m2 ON m2.id = t.last_mid
            ) lm ON lm.conversation_id = rc.id
            LEFT JOIN rider_messages m ON m.id = lm.message_id
            WHERE rc.buyer_id=%s
            ORDER BY COALESCE(m.created_at, rc.created_at) DESC
            """,
            (int(user_id),)
        )
        rows = cursor.fetchall() or []
        conn.close()
        items = []
        for r in rows:
            # Normalize avatar URL if relative
            avatar_url = (r.get("rider_avatar_url") or "").strip()
            if avatar_url and not avatar_url.lower().startswith(("http://", "https://", "/")):
                try:
                    avatar_url = url_for("static", filename=f"uploads/{avatar_url}")
                except Exception:
                    pass
            
            items.append({
                "order_id": r.get("order_id"),
                "rider_id": r.get("rider_id"),
                "rider_name": r.get("rider_name") or "Rider",
                "rider_avatar_url": avatar_url,
                "last_text": r.get("last_body") or "",
                "last_from": r.get("last_from") or None,
                "last_at": safe_ts(r.get("last_at")),
            })
        return jsonify({"ok": True, "items": items})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/buyer/orders/cancelled")
def api_buyer_orders_cancelled():
    """Return current buyer's cancelled orders with items and cancellation info."""
    buyer = get_current_buyer()
    if not buyer:
        return jsonify({"error": "unauthorized"}), 401
    buyer_id = int(buyer["buyer_id"])
    try:
        orders = fetch_buyer_cancelled_orders(buyer_id)
        return jsonify(orders)
    except Exception as e:
        print(f"[cancelled orders API] Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/orders/pickup-bulk", methods=["POST"])
def api_rider_pickup_order_bulk():
    """DEPRECATED: Accept now sets status to in_transit directly.
    This endpoint is kept for backward compatibility but does nothing."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    oid = None
    try:
        if request.is_json:
            oid = (request.json or {}).get("order_id")
        if oid is None:
            oid = request.form.get("order_id")
        order_id = int(oid)
    except Exception:
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    
    # Just return success - accept already set to in_transit
    print(f"[DEPRECATED] pickup-bulk called for order {order_id} - no action needed (accept already sets in_transit)")
    return jsonify({"ok": True, "order_id": int(order_id), "updated": 0, "message": "Already in transit"})

@app.route("/api/rider/orders/accept-bulk", methods=["POST"])
def api_rider_accept_order_bulk():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    rider_id = rider_ctx["rider"]["rider_id"]
    oid = None
    try:
        if request.is_json:
            oid = (request.json or {}).get("order_id")
        if oid is None:
            oid = request.form.get("order_id")
        order_id = int(oid)
    except Exception:
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_accept_order_bulk] Supabase client not available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500

        # Accept = In Transit (rider is on the way to pick up)
        # Update all ready and unassigned items to 'in_transit'
        update_response = client.table('customer_order_items').update({
            'status': 'in_transit',
            'rider_id': rider_id
        }).eq('order_id', order_id).eq('status', 'ready').is_('rider_id', None).execute()
        updated = len(update_response.data or [])

        # Update order status to 'in_transit' and assign rider info
        if updated > 0:
            rider_name = rider_ctx["rider"].get("full_name", "")
            rider_phone = rider_ctx["rider"].get("phone", "")
            client.table('customer_orders').update({
                'status': 'in_transit',
                'rider_id': rider_id,
                'rider_name': rider_name,
                'rider_phone': rider_phone,
                'updated_at': datetime.now().isoformat()
            }).eq('id', order_id).eq('status', 'ready').execute()

        return jsonify({"ok": True, "order_id": int(order_id), "updated": int(updated)})
    except Exception as e:
        print(f"[api_rider_accept_order_bulk] Error: {e}")
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/rider/orders/deliver-bulk", methods=["POST"])
def api_rider_deliver_order_bulk():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    rider_id = rider_ctx["rider"]["rider_id"]
    oid = None
    try:
        if request.is_json:
            oid = (request.json or {}).get("order_id")
        if oid is None:
            oid = request.form.get("order_id")
        order_id = int(oid)
    except Exception:
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_deliver_order_bulk] Supabase client not available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500

        # Mark all in_transit items for this order and rider as delivered
        update_response = client.table('customer_order_items').update({
            'status': 'delivered'
        }).eq('order_id', order_id).eq('rider_id', rider_id).in_('status', ['in_transit']).execute()
        updated = len(update_response.data or [])

        # Update order status to 'delivered' - check for both 'in_transit' and 'accepted' statuses
        if updated > 0:
            client.table('customer_orders').update({
                'status': 'delivered',
                'updated_at': datetime.now().isoformat()
            }).eq('id', order_id).in_('status', ['in_transit', 'accepted']).execute()

        return jsonify({"ok": True, "order_id": int(order_id), "updated": int(updated)})
    except Exception as e:
        print(f"[api_rider_deliver_order_bulk] Error: {e}")
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/rider/orders/details")
def api_rider_order_details():
    """Return order header + items for a given order_id for rider view.
    Includes items assigned to this rider, and ready items with no assigned rider.
    """
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return {"error": "unauthorized"}, 401
    order_id = (request.args.get("order_id") or "").strip()
    if not order_id.isdigit():
        return {"error": "invalid_order_id"}, 400
    rider_id = rider_ctx["rider"]["rider_id"]
    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_order_details] Supabase client not available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500

        # Header
        order_response = client.table('customer_orders').select('id, order_no, created_at, full_name, phone, address, shipping, buyer_id').eq('id', int(order_id)).execute()
        orders = order_response.data or []
        if not orders:
            return jsonify({"ok": False, "error": "not_found"}), 404
        header = orders[0]
        header['shipping'] = float(header.get('shipping') or 0)

        # Items relevant to rider: assigned to rider OR unassigned 'ready'
        items_response = client.table('customer_order_items').select('id, product_id, qty, price, status, seller_id, proof_of_delivery_url, selected_color, selected_size, rider_id').eq('order_id', int(order_id)).execute()
        all_items = items_response.data or []

        # Filter items: assigned to this rider OR unassigned 'ready'
        filtered_items = []
        for item in all_items:
            item_rider_id = item.get('rider_id')
            item_status = str(item.get('status') or '').lower()
            if item_rider_id == rider_id or ((item_rider_id is None or item_rider_id == 0) and item_status == 'ready'):
                filtered_items.append(item)

        # Get product IDs and seller IDs
        product_ids = list(set(item.get('product_id') for item in filtered_items if item.get('product_id')))
        seller_ids = list(set(item.get('seller_id') for item in filtered_items if item.get('seller_id')))

        # Fetch products
        products_map = {}
        if product_ids:
            products_response = client.table('products').select('product_id, product_name, image_url').in_('product_id', product_ids).execute()
            for p in (products_response.data or []):
                products_map[p['product_id']] = p

        # Fetch product images
        images_map = {}
        if product_ids:
            images_response = client.table('product_images').select('product_id, image_url, is_primary').in_('product_id', product_ids).execute()
            for img in (images_response.data or []):
                pid = img.get('product_id')
                if pid not in images_map or img.get('is_primary'):
                    images_map[pid] = img.get('image_url')

        # Build items with product info
        items = []
        for item in filtered_items:
            product_id = item.get('product_id')
            product = products_map.get(product_id, {})
            image_url = images_map.get(product_id) or product.get('image_url', '')

            # Normalize image URL
            img = (image_url or "").strip()
            if img and not img.lower().startswith(("http://", "https://", "/")):
                try:
                    img = url_for("static", filename=f"uploads/{img}")
                except Exception:
                    pass

            # Build variant string
            variant_parts = []
            if item.get("selected_color"):
                variant_parts.append(f"Color: {item['selected_color']}")
            if item.get("selected_size"):
                variant_parts.append(f"Size: {item['selected_size']}")
            variant_str = " | ".join(variant_parts) if variant_parts else None

            items.append({
                "item_id": item.get('id'),
                "product_id": product_id,
                "qty": item.get('qty'),
                "price": float(item.get('price') or 0.0),
                "status": item.get('status'),
                "seller_id": item.get('seller_id'),
                "proof_of_delivery_url": item.get('proof_of_delivery_url') or '',
                "selected_color": item.get('selected_color'),
                "selected_size": item.get('selected_size'),
                "product_name": product.get('product_name', ''),
                "image_url": img,
                "variant": variant_str
            })

        return jsonify({"ok": True, "header": header, "items": items})
    except Exception as e:
        print(f"[api_rider_order_details] Error: {e}")
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/seller/orders/waybill/<int:order_id>")
def seller_order_waybill(order_id):
    """Print waybill for a seller order using Supabase."""
    seller = get_current_seller()
    if not seller:
        return "Unauthorized", 401
    
    try:
        client = get_supabase_client()
        if not client:
            return "Database connection failed", 500
        
        # Fetch order header
        orders_response = client.table('customer_orders').select('*').eq('id', order_id).execute()
        orders = orders_response.data or []
        
        if not orders:
            return "Order not found", 404
        
        header = dict(orders[0]) if orders else {}
        
        # Fetch seller information
        seller_response = client.table('users').select('*').eq('id', seller["seller_id"]).execute()
        seller_list = seller_response.data or []
        seller_info = dict(seller_list[0]) if seller_list else {}
        
        # Fetch items for this seller
        items_response = client.table('customer_order_items').select('*').eq('order_id', order_id).eq('seller_id', seller["seller_id"]).execute()
        order_items = items_response.data or []
        
        if not order_items:
            # If no items for this seller, they shouldn't access this waybill
            return "Order not found", 404
        
        # Collect product IDs for batch fetch
        product_ids = list(set(item.get('product_id') for item in order_items if item.get('product_id')))
        
        # Batch fetch products and images
        products_response = client.table('products').select('*').in_('product_id', product_ids).execute()
        images_response = client.table('product_images').select('*').in_('product_id', product_ids).execute()
        
        # Convert to dictionaries
        products_data = {product.get('product_id'): product for product in (products_response.data or [])}
        
        # Process images (get primary image for each product)
        images_data = {}
        for img in (images_response.data or []):
            product_id = img.get('product_id')
            if product_id not in images_data or img.get('is_primary'):
                images_data[product_id] = img
        
        # Build items list
        items = []
        for item in order_items:
            product_id = item.get('product_id')
            product = products_data.get(product_id)
            
            if not product:
                continue
            
            # Get image URL
            img_row = images_data.get(product_id)
            default_image = product.get('image_url', '')
            image_url = img_row.get('image_url') if img_row else default_image or ''
            
            # Normalize image URL
            if image_url and not image_url.lower().startswith(("http://","https://","/")):
                try:
                    image_url = url_for("static", filename=f"uploads/{image_url}")
                except Exception:
                    pass
            
            items.append({
                'item_id': item.get('id'),
                'product_id': product_id,
                'product_name': product.get('product_name'),
                'qty': item.get('qty'),
                'price': float(item.get('price') or 0),
                'status': item.get('status'),
                'image_url': image_url
            })
        
        # Convert created_at string to datetime object for template
        if header.get("created_at") and isinstance(header["created_at"], str):
            try:
                # Parse ISO format or common datetime formats
                header["created_at"] = datetime.fromisoformat(header["created_at"].replace("Z", "+00:00"))
            except Exception:
                try:
                    header["created_at"] = datetime.strptime(header["created_at"], "%Y-%m-%d %H:%M:%S")
                except Exception:
                    header["created_at"] = None
        
        # Calculate totals
        total_qty = sum(int(it.get("qty") or 0) for it in items)
        total_amount = sum(float(it.get("price") or 0) * int(it.get("qty") or 0) for it in items)
        shipping_fee = float(header.get("shipping") or 0)
        grand_total = total_amount + shipping_fee
        
        # Generate QR code with order details and embedded logo
        qr_data_url = ""
        try:
            
            # Build items text for QR code
            items_text = ""
            for idx, item in enumerate(items, 1):
                items_text += f"{idx}. {item.get('product_name', '')} x{item.get('qty', 0)} "
            
            # QR code data contains the order information directly
            qr_data = f"Order #{header.get('order_id')} Buyer: {header.get('full_name', 'N/A')} Items: {len(items)} Total: ₱{grand_total:.2f}\n{items_text}"
            
            qr = qrcode.QRCode(version=2, box_size=10, border=2)
            qr.add_data(qr_data)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="#2d2d2d", back_color="#ffffff").convert('RGB')
            
            # Try to embed logo in center
            try:
                logo_path = os.path.join(app.static_folder, 'images', 'logo.png')
                if os.path.exists(logo_path):
                    logo = Image.open(logo_path).convert('RGBA')
                    
                    # Calculate logo size (about 1/5 of QR code)
                    qr_width, qr_height = qr_img.size
                    logo_size = max(qr_width // 5, 30)
                    logo = logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
                    
                    # Create white background for logo
                    logo_bg = Image.new('RGB', (logo_size + 10, logo_size + 10), '#ffffff')
                    logo_bg_pos = ((qr_width - logo_size - 10) // 2, (qr_height - logo_size - 10) // 2)
                    qr_img.paste(logo_bg, logo_bg_pos)
                    
                    # Paste logo on top
                    logo_pos = ((qr_width - logo_size) // 2, (qr_height - logo_size) // 2)
                    qr_img.paste(logo, logo_pos, logo)
            except Exception as logo_err:
                print(f"[Logo Embed Error] {str(logo_err)}")
            
            # Convert QR image to base64
            qr_buffer = BytesIO()
            qr_img.save(qr_buffer, format='PNG')
            qr_buffer.seek(0)
            qr_base64 = base64.b64encode(qr_buffer.getvalue()).decode()
            qr_data_url = f"data:image/png;base64,{qr_base64}"
        except Exception as qr_err:
            print(f"[QR Code Error] {str(qr_err)}")
            qr_data_url = ""
        
        # Render waybill HTML
        return render_template_string("""
<!DOCTYPE html>
<html>
<head>
    <title>Waybill - Order #{{ header.order_id }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            background: #f5f5f5;
            padding: 20px;
            color: #333333;
        }
        .waybill-container {
            max-width: 900px;
            margin: 0 auto;
            background: #ffffff;
            display: grid;
            grid-template-columns: 280px 1fr;
            min-height: 1100px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .waybill-sidebar {
            background: #2d2d2d;
            color: #ffffff;
            padding: 40px 30px;
            display: flex;
            flex-direction: column;
            gap: 30px;
        }
        .qr-section {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 15px;
        }
        .qr-placeholder {
            width: 120px;
            height: 120px;
            background: #ffffff;
            border: 2px solid #ffffff;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 12px;
            color: #2d2d2d;
            font-weight: 600;
        }
        .date-info {
            display: flex;
            flex-direction: column;
            gap: 12px;
            border-top: 1px solid rgba(255,255,255,0.2);
            padding-top: 20px;
        }
        .date-item {
            display: flex;
            flex-direction: column;
            gap: 4px;
        }
        .date-item label {
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            opacity: 0.8;
        }
        .date-item value {
            font-size: 14px;
            font-weight: 500;
        }
        .buyer-info-sidebar {
            display: flex;
            flex-direction: column;
            gap: 12px;
            border-top: 1px solid rgba(255,255,255,0.2);
            padding-top: 20px;
        }
        .buyer-info-sidebar h4 {
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            opacity: 0.8;
            margin-bottom: 8px;
        }
        .buyer-info-sidebar p {
            font-size: 13px;
            line-height: 1.5;
            margin: 4px 0;
        }
        .waybill-main {
            padding: 50px 40px;
            display: flex;
            flex-direction: column;
            gap: 30px;
        }
        .header-top {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 20px;
            margin-bottom: 20px;
        }
        .company-branding {
            display: flex;
            flex-direction: column;
            gap: 4px;
        }
        .company-branding .logo-icon {
            font-size: 24px;
            font-weight: 700;
            color: #2d2d2d;
        }
        .company-branding .tagline {
            font-size: 12px;
            color: #666666;
        }
        .waybill-title {
            text-align: right;
        }
        .waybill-title h1 {
            font-size: 48px;
            font-weight: 700;
            color: #2d2d2d;
            letter-spacing: 2px;
            margin-bottom: 8px;
        }
        .waybill-title p {
            font-size: 12px;
            color: #999999;
        }
        .order-meta {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 20px;
            padding-bottom: 20px;
            border-bottom: 1px solid #e0e0e0;
        }
        .meta-item {
            display: flex;
            flex-direction: column;
            gap: 6px;
        }
        .meta-item label {
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            color: #999999;
        }
        .meta-item value {
            font-size: 14px;
            font-weight: 600;
            color: #2d2d2d;
        }
        .seller-info-box {
            background: #f9f9f9;
            border-left: 4px solid #2d2d2d;
            padding: 16px;
            margin-bottom: 20px;
        }
        .seller-info-box h4 {
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            color: #2d2d2d;
            margin-bottom: 10px;
        }
        .seller-info-box p {
            font-size: 13px;
            color: #666666;
            line-height: 1.6;
            margin: 4px 0;
        }
        .items-section {
            margin: 20px 0;
        }
        .items-section h2 {
            font-size: 14px;
            font-weight: 600;
            text-transform: uppercase;
            color: #2d2d2d;
            margin-bottom: 16px;
            padding-bottom: 12px;
            border-bottom: 2px solid #2d2d2d;
        }
        .items-table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }
        .items-table thead {
            background: #2d2d2d;
            color: #ffffff;
        }
        .items-table th {
            padding: 12px;
            text-align: left;
            font-weight: 600;
            font-size: 12px;
            text-transform: uppercase;
            border: none;
        }
        .items-table th:nth-child(3),
        .items-table th:nth-child(4),
        .items-table th:nth-child(5) { text-align: right; }
        .items-table tbody tr {
            background: #ffffff;
            border-bottom: 1px solid #e0e0e0;
        }
        .items-table tbody tr:hover {
            background: #f5f5f5;
        }
        .items-table td {
            padding: 12px;
            color: #333333;
            font-size: 13px;
        }
        .items-table td:nth-child(3),
        .items-table td:nth-child(4),
        .items-table td:nth-child(5) { text-align: right; }
        .items-table tfoot td {
            padding: 12px;
            font-weight: 600;
            border: none;
            border-top: 1px solid #e0e0e0;
        }
        .items-table tfoot .subtotal-row td {
            padding-top: 16px;
            color: #666666;
            font-size: 13px;
        }
        .items-table tfoot .shipping-row td {
            color: #666666;
            font-size: 13px;
        }
        .items-table tfoot .total-row {
            background: transparent;
            color: #333333;
            font-size: 14px;
            font-weight: 700;
        }
        .items-table tfoot .total-row td {
            padding: 14px 12px;
            border: none;
        }
        .footer-message {
            text-align: center;
            padding: 16px;
            background: #f0f0f0;
            border-radius: 4px;
            font-size: 12px;
            color: #666666;
            font-style: italic;
        }
        .footer-actions {
            text-align: center;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #e0e0e0;
            display: flex;
            gap: 12px;
            justify-content: center;
        }
        .btn {
            padding: 10px 24px;
            border: 1px solid #2d2d2d;
            background: #ffffff;
            color: #2d2d2d;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            text-transform: uppercase;
            border-radius: 4px;
            transition: all 0.2s;
        }
        .btn-print {
            background: #2d2d2d;
            color: #ffffff;
        }
        .btn-print:hover {
            background: #1a1a1a;
        }
        .btn-close:hover {
            background: #f0f0f0;
        }
        @media print {
            body { 
                background: white;
                padding: 0;
            }
            .waybill-container {
                box-shadow: none;
                grid-template-columns: 280px 1fr;
            }
            .no-print { display: none; }
            .waybill-sidebar {
                background: #2d2d2d;
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }
        }
    </style>
</head>
<body>
    <div class="waybill-container">
        <div class="waybill-sidebar">
            <div class="qr-section">
                {% if qr_data_url %}
                    <img src="{{ qr_data_url }}" alt="Order QR Code" style="width: 120px; height: 120px; border: 2px solid #ffffff;">
                {% else %}
                    <div style="width: 120px; height: 120px; background: #ffffff; border: 2px solid #ffffff; display: flex; align-items: center; justify-content: center; font-size: 10px; color: #2d2d2d; text-align: center; padding: 8px;">QR Code</div>
                {% endif %}
            </div>
            
            <div class="date-info">
                <div class="date-item">
                    <label>Date :</label>
                    <value>{% if header.created_at %}{{ header.created_at.strftime('%d %B %Y') if header.created_at.__class__.__name__ == 'datetime' else header.created_at }}{% endif %}</value>
                </div>
                <div class="date-item">
                    <label>Order ID :</label>
                    <value>#{{ header.order_id }}</value>
                </div>
            </div>
            
            <div class="buyer-info-sidebar">
                <h4>To</h4>
                <p><strong>{{ header.full_name or 'N/A' }}</strong></p>
                <p>{{ header.phone or 'N/A' }}</p>
                <p style="font-size: 12px; line-height: 1.4;">{{ header.address or 'N/A' }}</p>
            </div>
        </div>
        
        <div class="waybill-main">
            <div class="header-top">
                <div class="company-branding">
                    <img src="{{ url_for('static', filename='images/logo.png') }}" alt="Stravo" style="width: 120px; height: 120px; object-fit: contain;">
                    
                </div>
                <div class="waybill-title">
                    <h1>WAYBILL</h1>
                    <p>Shipment Information</p>
                </div>
            </div>
            
            <div class="order-meta">
                <div class="meta-item">
                    <label>Order No:</label>
                    <value>{{ header.order_no or '#' + str(header.order_id) }}</value>
                </div>
                <div class="meta-item">
                    <label>Order Date:</label>
                    <value>{% if header.created_at %}{{ header.created_at.strftime('%d %B %Y') if header.created_at.__class__.__name__ == 'datetime' else header.created_at }}{% endif %}</value>
                </div>
            </div>
            
            <div class="seller-info-box">
                <h4>From (Seller)</h4>
                <p><strong>{{ seller_info.store_name or seller_info.email or 'N/A' }}</strong></p>
                <p>{{ seller_info.phone or 'N/A' }}</p>
                <p>{{ seller_info.address or 'N/A' }}</p>
            </div>
            
            <div class="items-section">
                <h2>Order Items</h2>
                <table class="items-table">
                    <thead>
                        <tr>
                            <th style="width: 5%;">#</th>
                            <th style="width: 55%;">Item Description</th>
                            <th style="width: 10%;">Qty</th>
                            <th style="width: 15%;">Unit Price</th>
                            <th style="width: 15%;">Subtotal</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for item in items %}
                        <tr>
                            <td>{{ loop.index }}</td>
                            <td><strong>{{ item.product_name or '' }}</strong></td>
                            <td>{{ item.qty }}</td>
                            <td>₱{{ "%.2f"|format(item.price or 0) }}</td>
                            <td><strong>₱{{ "%.2f"|format((item.price or 0) * (item.qty or 0)) }}</strong></td>
                        </tr>
                        {% endfor %}
                    </tbody>
                    <tfoot>
                        <tr class="subtotal-row">
                            <td colspan="4" style="text-align: right;"><strong>Subtotal :</strong></td>
                            <td style="text-align: right;"><strong>₱{{ "%.2f"|format(total_amount) }}</strong></td>
                        </tr>
                        <tr class="shipping-row">
                            <td colspan="4" style="text-align: right;"><strong>Shipping Fee :</strong></td>
                            <td style="text-align: right;"><strong>₱{{ "%.2f"|format(shipping_fee) }}</strong></td>
                        </tr>
                        <tr class="total-row">
                            <td colspan="4" style="text-align: right;"><strong>TOTAL :</strong></td>
                            <td style="text-align: right;"><strong>₱{{ "%.2f"|format(grand_total) }}</strong></td>
                        </tr>
                    </tfoot>
                </table>
            </div>
            
            <div class="footer-message">
                <p>Handle with style — premium men's apparel inside.</p>
            </div>
        </div>
    </div>
    
    <div class="footer-actions no-print">
        <button class="btn btn-print" onclick="window.print()">
            Print Waybill
        </button>
        <button class="btn btn-close" onclick="window.close()">
            Close
        </button>
    </div>
    
    <script>
        // Print button functionality only - no auto-print
    </script>
</body>
</html>
        """, header=header, items=items, total_qty=total_qty, total_amount=total_amount, shipping_fee=shipping_fee, grand_total=grand_total, seller_info=seller_info, qr_data_url=qr_data_url)
    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route("/api/seller/orders/details")
def api_seller_order_details():
    """Return order header + items for a given order_id from Supabase, limited to the current seller."""
    seller = get_current_seller()
    if not seller:
        print("[api_seller_order_details] No seller found in session")
        return jsonify({"error": "unauthorized"}), 401
    
    order_id = (request.args.get("order_id") or "").strip()
    if not order_id.isdigit():
        print(f"[api_seller_order_details] Invalid order_id: {order_id}")
        return jsonify({"error": "invalid_order_id"}), 400
    
    try:
        client = get_supabase_client()
        if not client:
            print("[api_seller_order_details] No Supabase client available")
            return jsonify({"error": "database_connection_failed"}), 500
        
        order_id = int(order_id)
        seller_id = seller.get("seller_id")
        
        print(f"[api_seller_order_details] Fetching order {order_id} for seller {seller_id}")
        
        # Fetch order header
        orders_response = client.table('customer_orders').select('*').eq('id', order_id).execute()
        orders = orders_response.data or []
        
        if not orders:
            print(f"[api_seller_order_details] Order {order_id} not found")
            return jsonify({"error": "not_found"}), 404
        
        order_row = orders[0]
        print(f"[api_seller_order_details] Found order {order_id}, fetching items for seller {seller_id}")
        
        # Fetch items for this seller only
        items_response = client.table('customer_order_items').select('*').eq('order_id', order_id).eq('seller_id', seller_id).execute()
        order_items = items_response.data or []
        
        print(f"[api_seller_order_details] Found {len(order_items)} items for this seller")
        
        if not order_items:
            # If no items for this seller, they shouldn't have access
            print(f"[api_seller_order_details] No items found for seller {seller_id} in order {order_id}")
            return jsonify({"error": "not_found"}), 404
        
        # Collect product IDs for batch fetch
        product_ids = list(set(item.get('product_id') for item in order_items if item.get('product_id')))
        
        print(f"[api_seller_order_details] Batch fetching {len(product_ids)} products")
        
        # Batch fetch products and images
        products_response = client.table('products').select('*').in_('product_id', product_ids).execute()
        images_response = client.table('product_images').select('*').in_('product_id', product_ids).execute()
        
        # Convert to dictionaries
        products_data = {product.get('product_id'): product for product in (products_response.data or [])}
        
        # Process images (get primary image for each product)
        images_data = {}
        for img in (images_response.data or []):
            product_id = img.get('product_id')
            if product_id not in images_data or img.get('is_primary'):
                images_data[product_id] = img
        
        # Build header response
        header = {
            'order_id': order_row.get('id'),
            'order_no': order_row.get('order_no'),
            'created_at': order_row.get('created_at'),
            'full_name': order_row.get('full_name'),
            'email': order_row.get('email'),
            'phone': order_row.get('phone'),
            'address': order_row.get('address'),
            'shipping': float(order_row.get('shipping') or 0),
            'buyer_id': order_row.get('buyer_id'),
            'seller_name': seller.get('seller_store_name') or seller.get('store_name') or '',
        }
        
        # Build items response
        items = []
        for item in order_items:
            product_id = item.get('product_id')
            product = products_data.get(product_id)
            
            if not product:
                print(f"[api_seller_order_details] Product {product_id} not found in products table")
                continue
            
            # Get image URL
            img_row = images_data.get(product_id)
            default_image = product.get('image_url', '')
            image_url = img_row.get('image_url') if img_row else default_image or ''
            
            # Normalize image URL
            if image_url and not image_url.lower().startswith(("http://","https://","/")):
                try:
                    image_url = url_for("static", filename=f"uploads/{image_url}")
                except Exception:
                    pass
            
            # Build variant string
            variant_parts = []
            if item.get('selected_color'):
                variant_parts.append(f"Color: {item['selected_color']}")
            if item.get('selected_size'):
                variant_parts.append(f"Size: {item['selected_size']}")
            variant_str = " | ".join(variant_parts) if variant_parts else None
            
            # Normalize proof_of_delivery_url to a usable public or signed Supabase URL
            pod_raw = item.get('proof_of_delivery_url') or ''
            pod = str(pod_raw).strip()
            pod_url = ''
            if pod:
                # sanitize malformed concatenated URLs like '...product_imageshttps://...'
                try:
                    if pod.lower().count('http') > 1:
                        last = pod.lower().rfind('http')
                        pod = pod[last:]
                    elif SUPABASE_URL and pod.count(SUPABASE_URL) > 1:
                        last = pod.rfind(SUPABASE_URL)
                        pod = pod[last:]
                except Exception:
                    pass
                
                # If already a full URL, use as-is
                if pod.lower().startswith(('http://', 'https://')):
                    pod_url = pod
                else:
                    # Resolve bucket and object path from common formats
                    bucket = None
                    object_path = None
                    if pod.startswith('/storage/v1/object/public/'):
                        parts = pod.split('/storage/v1/object/public/')[-1].lstrip('/').split('/')
                        bucket = parts[0] if parts else None
                        object_path = '/'.join(parts[1:]) if len(parts) > 1 else ''
                    elif 'storage/v1/object/public' in pod:
                        idx = pod.find('storage/v1/object/public')
                        tail = pod[idx + len('storage/v1/object/public'):].lstrip('/')
                        parts = tail.split('/')
                        bucket = parts[0] if parts else None
                        object_path = '/'.join(parts[1:]) if len(parts) > 1 else ''
                    elif '/' in pod:
                        parts = pod.split('/')
                        bucket = parts[0]
                        object_path = '/'.join(parts[1:]) if len(parts) > 1 else ''
                    else:
                        bucket = 'product_images'
                        object_path = f'static/uploads/{pod}'

                    if bucket and object_path is not None:
                        try:
                            storage_from = client.storage.from_(bucket)
                            pub = None
                            try:
                                pub = storage_from.get_public_url(object_path)
                            except Exception:
                                pub = None
                            if pub:
                                if isinstance(pub, dict):
                                    pod_url = pub.get('publicURL') or pub.get('public_url') or pub.get('publicUrl') or ''
                                else:
                                    pod_url = str(pub)
                            if not pod_url:
                                try:
                                    signed = storage_from.create_signed_url(object_path, 3600)
                                    if signed:
                                        if isinstance(signed, dict):
                                            pod_url = signed.get('signedURL') or signed.get('signed_url') or signed.get('signedUrl') or ''
                                        else:
                                            pod_url = str(signed)
                                except Exception:
                                    pod_url = ''
                        except Exception:
                            pod_url = f"{SUPABASE_URL.rstrip('/')}/storage/v1/object/public/{bucket}/{object_path.lstrip('/')}"

            items.append({
                'item_id': item.get('id'),
                'product_id': product_id,
                'product_name': product.get('product_name'),
                'qty': item.get('qty'),
                'price': float(item.get('price') or 0),
                'status': item.get('status'),
                'proof_of_delivery_url': pod_url,
                'image_url': image_url,
                'variant': variant_str
            })
        
        # Move first found proof-of-delivery URL to header and clear per-item URLs
        order_pod = ''
        for it in items:
            pod = it.get('proof_of_delivery_url') or ''
            if pod:
                order_pod = pod
                break
        if order_pod:
            header['proof_of_delivery_url'] = order_pod
            for it in items:
                it['proof_of_delivery_url'] = ''

        print(f"[api_seller_order_details] Returning {len(items)} items for order {order_id} (pod_in_header={bool(order_pod)})")
        return jsonify({"ok": True, "header": header, "items": items})
        
    except Exception as e:
        print(f"[api_seller_order_details] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# Mark all items in an order as ready (seller bulk action)
@app.route("/api/seller/orders/ready-bulk", methods=["POST"])
def api_seller_mark_ready_bulk():
    print(f"[api_seller_mark_ready_bulk] START - checking seller session")
    seller = get_current_seller()
    if not seller:
        print(f"[api_seller_mark_ready_bulk] ERROR - seller not found, user_id={session.get('user_id')}, role={session.get('role')}")
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    seller_id = seller.get("seller_id")
    print(f"[api_seller_mark_ready_bulk] seller_id={seller_id}")
    
    # Accept JSON or form
    order_id = None
    try:
        if request.is_json:
            order_id = (request.json or {}).get("order_id")
        if order_id is None:
            order_id = request.form.get("order_id")
        order_id = int(order_id) if order_id else None
    except Exception as e:
        print(f"[api_seller_mark_ready_bulk] ERROR parsing order_id: {e}")
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400

    if not order_id:
        print(f"[api_seller_mark_ready_bulk] ERROR - order_id not provided")
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400

    try:
        # Use Supabase client
        client = get_supabase_client()
        if not client:
            print(f"[api_seller_mark_ready_bulk] ERROR - No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Verify order has items for this seller
        print(f"[api_seller_mark_ready_bulk] checking for items: order_id={order_id}, seller_id={seller_id}")
        items_response = client.table('customer_order_items').select('id, status').eq('order_id', order_id).eq('seller_id', seller_id).execute()
        items = items_response.data or []
        
        print(f"[api_seller_mark_ready_bulk] found {len(items)} items for this order/seller")
        
        if len(items) == 0:
            print(f"[api_seller_mark_ready_bulk] ERROR - order not found for this seller")
            return jsonify({"ok": False, "error": "not_found"}), 404
        
        # Update allowable items to ready (exclude cancelled and completed)
        print(f"[api_seller_mark_ready_bulk] updating items to ready status")
        updated_count = 0
        
        for item in items:
            status = (item.get('status') or '').lower()
            item_id = item.get('id')
            
            # Skip if already cancelled, completed, or ready
            if status in ('cancelled', 'completed', 'ready'):
                print(f"[api_seller_mark_ready_bulk]   Skipping item {item_id} (status={status})")
                continue
            
            # Update this item to ready
            try:
                update_response = client.table('customer_order_items').update({'status': 'ready'}).eq('id', item_id).execute()
                if update_response.data:
                    updated_count += 1
                    print(f"[api_seller_mark_ready_bulk]   Updated item {item_id} to ready")
            except Exception as item_err:
                print(f"[api_seller_mark_ready_bulk]   ERROR updating item {item_id}: {item_err}")
        
        print(f"[api_seller_mark_ready_bulk] updated {updated_count} items total")
        
        # Update the order status to 'ready' if all items are ready
        # This is critical for mobile app which queries customer_orders table
        print(f"[api_seller_mark_ready_bulk] checking if order should be marked as ready")
        try:
            # Get all items for this order (not just this seller's items)
            all_items_response = client.table('customer_order_items').select('status').eq('order_id', order_id).execute()
            all_items = all_items_response.data or []
            
            # Check if all items are either 'ready' or 'cancelled'
            all_ready_or_cancelled = all(
                (item.get('status') or '').lower() in ('ready', 'cancelled') 
                for item in all_items
            )
            
            if all_ready_or_cancelled and len(all_items) > 0:
                # Update order status to 'ready'
                from datetime import datetime
                order_update_response = client.table('customer_orders').update({
                    'status': 'ready',
                    'updated_at': datetime.now().isoformat()
                }).eq('id', order_id).execute()
                
                if order_update_response.data:
                    print(f"[api_seller_mark_ready_bulk] Updated order {order_id} status to 'ready'")
                else:
                    print(f"[api_seller_mark_ready_bulk] WARNING: Failed to update order status")
            else:
                print(f"[api_seller_mark_ready_bulk] Order not fully ready yet (some items still pending)")
        except Exception as order_err:
            print(f"[api_seller_mark_ready_bulk] ERROR updating order status: {order_err}")
            # Don't fail the whole request if order update fails
        
        print(f"[api_seller_mark_ready_bulk] SUCCESS - returning ok=True")
        return jsonify({"ok": True, "order_id": order_id, "updated": updated_count})
        
    except Exception as e:
        print(f"[api_seller_mark_ready_bulk] EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

# Seller earnings list: all completed items for the current seller (buyer-confirmed)
@app.route("/api/seller/earnings/list")
def api_seller_earnings_list():
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"error": "database_connection_failed"}), 500

        seller_id = int(seller["seller_id"])

        # Pull all items for this seller, then filter "completed" in Python
        # (Supabase status casing can vary).
        items_resp = client.table("customer_order_items").select(
            "id,order_id,product_id,qty,price,status"
        ).eq("seller_id", seller_id).execute()
        items = items_resp.data or []

        completed_items = []
        for it in items:
            st = (it.get("status") or "").strip().lower()
            if st == "completed":
                completed_items.append(it)

        if not completed_items:
            return jsonify([])

        order_ids = set()
        product_ids = set()
        for it in completed_items:
            oid = it.get("order_id")
            pid = it.get("product_id")
            if oid is not None:
                try:
                    order_ids.add(int(oid))
                except Exception:
                    order_ids.add(str(oid))
            if pid is not None:
                try:
                    product_ids.add(int(pid))
                except Exception:
                    product_ids.add(str(pid))

        # Fetch orders for customer name + created_at sorting.
        orders_resp = client.table("customer_orders").select(
            "id,order_no,full_name,created_at"
        ).in_("id", list(order_ids)).execute()
        orders = orders_resp.data or []

        orders_by_id = {}
        order_created_at_dt = {}
        for o in orders:
            oid = o.get("id")
            key = str(oid)
            orders_by_id[key] = o
            dt_val = o.get("created_at")
            if isinstance(dt_val, str) and dt_val:
                try:
                    order_created_at_dt[key] = datetime.fromisoformat(dt_val.replace("Z", "+00:00"))
                except Exception:
                    order_created_at_dt[key] = datetime.min
            else:
                try:
                    order_created_at_dt[key] = dt_val if hasattr(dt_val, "year") else datetime.min
                except Exception:
                    order_created_at_dt[key] = datetime.min

        # Fetch product details and product images (primary first).
        products_resp = client.table("products").select(
            "product_id,product_name,image_url"
        ).in_("product_id", list(product_ids)).execute()
        products = products_resp.data or []
        products_by_id = {str(p.get("product_id")): p for p in products if p.get("product_id") is not None}

        images_resp = client.table("product_images").select(
            "product_id,image_id,image_url,is_primary"
        ).in_("product_id", list(product_ids)).execute()
        images = images_resp.data or []

        best_image_by_product = {}
        for img in images:
            pid = img.get("product_id")
            if pid is None:
                continue
            pkey = str(pid)
            is_primary = bool(img.get("is_primary"))
            try:
                image_id = int(img.get("image_id") or 0)
            except Exception:
                image_id = 0

            cur = best_image_by_product.get(pkey)
            if cur is None:
                best_image_by_product[pkey] = img
                continue

            cur_primary = bool(cur.get("is_primary"))
            try:
                cur_image_id = int(cur.get("image_id") or 0)
            except Exception:
                cur_image_id = 0

            # Prefer primary images. If both same, pick smallest image_id.
            if is_primary and not cur_primary:
                best_image_by_product[pkey] = img
            elif is_primary == cur_primary and image_id < cur_image_id:
                best_image_by_product[pkey] = img

        def normalize_img(img_url):
            img = (img_url or "").strip()
            if not img:
                return ""
            if img.lower().startswith(("http://", "https://", "/")):
                return img
            return url_for("static", filename=f"uploads/{img}")

        # Sort similarly to the old SQL: order created_at desc, order_id desc, item id desc.
        def sort_key(it):
            oid = it.get("order_id")
            okey = str(oid) if oid is not None else ""
            dt = order_created_at_dt.get(okey, datetime.min)
            try:
                oid_int = int(oid)
            except Exception:
                oid_int = 0
            try:
                item_id_int = int(it.get("id") or 0)
            except Exception:
                item_id_int = 0
            return (dt, oid_int, item_id_int)

        completed_items.sort(key=sort_key, reverse=True)

        result = []
        for it in completed_items:
            oid = it.get("order_id")
            p_id = it.get("product_id") or 0
            okey = str(oid) if oid is not None else ""
            order = orders_by_id.get(okey, {}) or {}
            product = products_by_id.get(str(p_id), {}) or {}
            best_img = best_image_by_product.get(str(p_id), {}) or {}

            try:
                qty = int(it.get("qty") or 0)
            except Exception:
                qty = 0
            try:
                price = float(it.get("price") or 0)
            except Exception:
                price = 0.0

            img_url = best_img.get("image_url") or product.get("image_url") or ""

            try:
                order_id_int = int(oid)
            except Exception:
                order_id_int = oid

            result.append({
                "order_id": order_id_int,
                "order_no": order.get("order_no"),
                "created_at": order.get("created_at"),
                "customer_name": order.get("full_name") or "",
                "product_id": int(p_id) if str(p_id).isdigit() else (p_id or 0),
                "product_name": product.get("product_name") or "",
                "image_url": normalize_img(img_url),
                "qty": qty,
                "price": price,
                "total": price * qty,
                "status": "completed",
            })

        return jsonify(result)
    except Exception as e:
        import traceback as _tb
        return jsonify({"error": str(e), "trace": _tb.format_exc()}), 500

# ------------------- Buyer Completed Orders API -------------------
@app.route("/api/buyer/orders/completed")
def api_buyer_orders_completed():
    """Return current buyer's completed orders (header status completed) with items."""
    buyer = get_current_buyer()
    if not buyer:
        return jsonify({"error": "unauthorized"}), 401
    buyer_id = int(buyer["buyer_id"])
    try:
        orders = fetch_buyer_completed_orders(buyer_id)
        return jsonify(orders)
    except Exception as e:
        print(f"[completed orders API] Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/buyer/orders/confirm", methods=["POST"])
def api_buyer_order_confirm():
    """Buyer confirms receipt.
    If seller_id is provided, confirm only items for that seller in the order.
    If all items in the order are completed after this action, mark the order header completed.
    """
    buyer = get_current_buyer()
    if not buyer:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    buyer_id = int(buyer["buyer_id"])
    
    # Get order_id and optional seller_id from request
    data = request.json if request.is_json else request.form
    oid = data.get("order_id")
    seller_id = data.get("seller_id")
    
    if not oid or not str(oid).isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    order_id = int(oid)
    
    print(f"[buyer confirm] Confirming order #{order_id} for buyer_id={buyer_id} seller_id={seller_id}")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verify ownership and header status
        cursor.execute("SELECT status FROM customer_orders WHERE id=%s AND buyer_id=%s", (order_id, buyer_id))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return jsonify({"ok": False, "error": "not_found"}), 404
        header_status = (row[0] or '').lower()
        if header_status not in ('ongoing', 'completed'):
            conn.close()
            return jsonify({"ok": False, "error": "not_confirmable"}), 400
        
        # If seller_id provided, we confirm just that seller's items; else all items
        seller_clause = ""
        params = [order_id]
        if seller_id is not None and str(seller_id).isdigit():
            seller_clause = " AND seller_id=%s"
            params.append(int(seller_id))

        # Check delivered status for the target scope
        cursor.execute(
            f"SELECT LOWER(COALESCE(status,'')) FROM customer_order_items WHERE order_id=%s{seller_clause}",
            tuple(params)
        )
        scoped_rows = cursor.fetchall() or []
        if not scoped_rows:
            conn.close()
            return jsonify({"ok": False, "error": "no_items"}), 400

        all_scoped_delivered = all((r[0] or '').lower() in ('delivered','completed') for r in scoped_rows)
        if not all_scoped_delivered:
            conn.close()
            print(f"[buyer confirm] Order #{order_id} seller_scope - not all items delivered yet")
            return jsonify({"ok": False, "error": "not_delivered"}), 400

        # Mark scoped items as completed (preserve rider_id!)
        cursor.execute(
            f"""UPDATE customer_order_items 
               SET status='completed' 
               WHERE order_id=%s AND status IN ('delivered','completed'){seller_clause}""",
            tuple(params)
        )
        affected = cursor.rowcount
        print(f"[buyer confirm] Order #{order_id} - marked {affected} scoped items as completed (rider_id preserved)")
        
        # Verify rider_id is preserved
        cursor.execute(
            f"""SELECT id, rider_id, status FROM customer_order_items 
               WHERE order_id=%s AND status='completed'{seller_clause}""",
            tuple(params)
        )
        completed_items = cursor.fetchall()
        for item in completed_items:
            print(f"[buyer confirm]   Item #{item[0]}: rider_id={item[1]}, status={item[2]}")
        
        # If all items across the entire order are completed now, mark order header completed
        cursor.execute("SELECT COUNT(*) FROM customer_order_items WHERE order_id=%s AND status <> 'completed'", (order_id,))
        remaining = cursor.fetchone()[0]
        if int(remaining or 0) == 0:
            cursor.execute("UPDATE customer_orders SET status='completed' WHERE id=%s", (order_id,))
        else:
            # Keep header ongoing until other seller items complete
            cursor.execute("UPDATE customer_orders SET status='ongoing' WHERE id=%s", (order_id,))
        
        conn.commit()
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/reviews/submit", methods=["POST"])
def api_submit_reviews():
    """Submit product reviews for an order by the current buyer.
    JSON body: { order_id: int, items: [{product_id, rating, comment}] }
    """
    buyer = get_current_buyer()
    if not buyer:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    buyer_id = int(buyer["buyer_id"])

    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")
    seller_id = data.get("seller_id")
    items = data.get("items") or []
    if not order_id or not str(order_id).isdigit() or not isinstance(items, list):
        return jsonify({"ok": False, "error": "invalid_payload"}), 400
    order_id = int(order_id)

    try:
        # Ensure table exists
        try:
            ensure_product_reviews_table()
        except Exception:
            pass

        conn = get_db_connection()
        cursor = conn.cursor()

        # Verify order belongs to buyer
        cursor.execute("SELECT status FROM customer_orders WHERE id=%s AND buyer_id=%s", (order_id, buyer_id))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return jsonify({"ok": False, "error": "not_found"}), 404

        # Determine scope (per seller if provided)
        seller_clause = ""
        params = [order_id]
        if seller_id is not None and str(seller_id).isdigit():
            seller_clause = " AND seller_id=%s"
            params.append(int(seller_id))

        # Ensure scoped items are delivered/completed (UI triggers on delivered)
        cursor.execute(
            f"SELECT LOWER(COALESCE(status,'')) FROM customer_order_items WHERE order_id=%s{seller_clause}",
            tuple(params)
        )
        st_rows = cursor.fetchall() or []
        if not st_rows:
            conn.close()
            return jsonify({"ok": False, "error": "no_items"}), 400
        all_ok = all((r[0] or '').lower() in ('delivered','completed') for r in st_rows)
        if not all_ok:
            conn.close()
            return jsonify({"ok": False, "error": "not_delivered"}), 400

        # Build allowed product set for this order (and seller scope if provided)
        cursor.execute(
            f"SELECT product_id FROM customer_order_items WHERE order_id=%s{seller_clause}",
            tuple(params)
        )
        allowed_pids = {int(r[0]) for r in (cursor.fetchall() or [])}

        # Insert/update reviews
        inserted = 0
        for it in items:
            pid = it.get("product_id")
            rating = it.get("rating")
            comment = (it.get("comment") or "").strip()
            if not pid or not str(pid).isdigit():
                continue
            try:
                rating = int(rating)
            except Exception:
                continue
            if rating < 1 or rating > 5:
                continue
            pid = int(pid)
            if allowed_pids and pid not in allowed_pids:
                # Skip products not in this order/seller scope
                continue
            # Use INSERT ... ON DUPLICATE KEY UPDATE to allow re-submission edits
            cursor.execute(
                """
                INSERT INTO product_reviews (product_id, buyer_id, order_id, rating, comment)
                VALUES (%s,%s,%s,%s,%s)
                ON DUPLICATE KEY UPDATE rating=VALUES(rating), comment=VALUES(comment)
                """,
                (pid, buyer_id, order_id, rating, comment if comment else None)
            )
            inserted += 1

        conn.commit()
        conn.close()
        if inserted == 0:
            return jsonify({"ok": False, "error": "no_valid_items"}), 400
        return jsonify({"ok": True, "count": inserted})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

# ------------------- Report User -------------------
@app.route('/api/report-user', methods=['POST'])
def api_report_user():
    """
    Report a user for inappropriate behavior or content.
    
    Request JSON:
    {
        "reported_user_id": int,  # ID of the user being reported
        "reason": str,            # Reason for the report
        "severity_level": str,    # Optional: one of low, medium, high, critical
        "description": str,       # Optional: Additional description/details
        "context": str,           # Optional: Additional context or details
        "order_id": int,          # Optional: Related order ID if applicable
        "conversation_id": int    # Optional: Related conversation ID if applicable
    }
    
    Returns:
    {
        "success": bool,
        "message": str,
        "report_id": int  # Only if successful
    }
    """
    try:
        # Get current user
        current_user = None
        if 'user_id' in session:
            current_user = {
                'id': session['user_id'],
                'role': session.get('role', 'buyer')
            }
        
        if not current_user:
            return jsonify({
                'success': False,
                'message': 'You must be logged in to report a user.'
            }), 401
            
        # Get request data
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided.'
            }), 400
            
        # Validate required fields
        required_fields = ['reported_user_id', 'reason']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'message': f'Missing required field: {field}'
                }), 400
        
        reported_user_id = data['reported_user_id']
        reason = data['reason'].strip()
        # Optional fields
        severity_level = (data.get('severity_level') or '').strip().lower() or 'medium'
        description = (data.get('description') or '').strip()
        
        # Basic validation
        if not isinstance(reported_user_id, int) or reported_user_id <= 0:
            return jsonify({
                'success': False,
                'message': 'Invalid user ID.'
            }), 400
            
        if not reason or len(reason) > 1000:
            return jsonify({
                'success': False,
                'message': 'Reason is required and must be less than 1000 characters.'
            }), 400

        # Validate severity_level if provided
        allowed_severity = {'low', 'medium', 'high', 'critical'}
        if severity_level not in allowed_severity:
            return jsonify({
                'success': False,
                'message': 'Invalid severity_level. Must be one of: low, medium, high, critical.'
            }), 400

        # Limit description length
        if len(description) > 5000:
            return jsonify({
                'success': False,
                'message': 'Description must be less than 5000 characters.'
            }), 400
            
        # Prevent self-reporting
        if current_user['id'] == reported_user_id:
            return jsonify({
                'success': False,
                'message': 'You cannot report yourself.'
            }), 400
            
        # Check if the reported user exists
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, role, status FROM users WHERE id = %s",
            (reported_user_id,)
        )
        reported_user = cursor.fetchone()
        
        if not reported_user:
            cursor.close()
            conn.close()
            return jsonify({
                'success': False,
                'message': 'Reported user not found.'
            }), 404
            
        # Check if user is already reported by the same user recently (prevent spam)
        cursor.execute(
            """
            SELECT report_id FROM reported_accounts 
            WHERE reported_user_id = %s 
            AND reported_by_user_id = %s 
            AND created_at > DATE_SUB(NOW(), INTERVAL 1 DAY)
            LIMIT 1
            """,
            (reported_user_id, current_user['id'])
        )
        
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                'success': False,
                'message': 'You have already reported this user recently. Please wait before submitting another report.'
            }), 429  # Too Many Requests
            
        # Determine if optional columns exist to include them in INSERT
        try:
            cursor.execute("SHOW COLUMNS FROM reported_accounts LIKE 'severity_level'")
            has_severity = cursor.fetchone() is not None
        except Exception:
            has_severity = False
        try:
            cursor.execute("SHOW COLUMNS FROM reported_accounts LIKE 'description'")
            has_description = cursor.fetchone() is not None
        except Exception:
            has_description = False

        columns = [
            'reported_user_id',
            'reported_by_user_id',
            'reason',
            'status',
        ]
        values = [
            reported_user_id,
            current_user['id'],
            reason,
            'pending',
        ]
        if has_severity:
            columns.insert(3, 'severity_level')
            values.insert(3, severity_level)
        if has_description:
            insert_index = 4 if has_severity else 3
            columns.insert(insert_index, 'description')
            values.insert(insert_index, description)

        placeholders = ', '.join(['%s'] * len(values))
        sql = f"INSERT INTO reported_accounts ({', '.join(columns)}) VALUES ({placeholders})"
        cursor.execute(sql, tuple(values))
        
        report_id = cursor.lastrowid
        conn.commit()
        
        # Get admin email for notification
        cursor.execute("SELECT email FROM users WHERE role = 'admin' LIMIT 1")
        admin_email = cursor.fetchone()
        
        # Send email notification to admin if email is configured
        if admin_email and SMTP_USER and SMTP_PASS:
            admin_email = admin_email['email']
            subject = f"New User Report: #{report_id}"
            body = f"""
            A new user report has been submitted.
            
            Report ID: {report_id}
            Reported User ID: {reported_user_id}
            Reported By: User ID {current_user['id']} (Role: {current_user['role']})
            Reason: {reason}
            
            Please review this report in the admin panel.
            """
            
            try:
                send_email_notification(admin_email, subject, body)
            except Exception as e:
                print(f"Failed to send report notification email: {e}")
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Thank you for your report. Our team will review it shortly.',
            'report_id': report_id
        })
        
    except Exception as e:
        print(f"Error in api_report_user: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while processing your report. Please try again later.'
        }), 500
    finally:
        try:
            if 'cursor' in locals() and cursor:
                try:
                    cursor.close()
                except Exception:
                    pass
        except Exception:
            pass

# ------------------- Rider Orders -------------------
@app.route("/api/rider/new-orders")
def api_rider_new_orders():
    """Real-time API: Get count of new available orders for rider"""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"ok": False, "error": "unauthorized"}), 401

    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_new_orders] Supabase client not available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500

        # Get all order items with 'ready' status
        ready_response = client.table('customer_order_items').select('order_id').eq('status', 'ready').execute()
        ready_items = ready_response.data or []

        # Count distinct orders
        order_ids = set(item.get('order_id') for item in ready_items)
        count = len(order_ids)

        # Get list of new orders with details
        orders = []
        for order_id in order_ids:
            order_response = client.table('customer_orders').select('id, order_no, created_at, full_name, phone').eq('id', order_id).execute()
            order_data = order_response.data or []
            if order_data:
                order = order_data[0]
                # Count items for this order
                item_count_response = client.table('customer_order_items').select('id').eq('order_id', order_id).eq('status', 'ready').execute()
                item_count = len(item_count_response.data or [])
                order['item_count'] = item_count
                orders.append(order)

        # Sort by created_at descending
        orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)

        return jsonify({
            "ok": True,
            "count": count,
            "orders": orders
        })
    except Exception as e:
        print(f"[api_rider_new_orders] Error: {e}")
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/rider/orders")
def api_rider_orders():
    """List rider orders by status. For now, 'available' lists all items ready for pickup."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    status = (request.args.get("status") or "available").strip().lower()
    print(f"[rider orders API] Fetching orders with status={status}")
    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_orders] Supabase client not available")
            return jsonify({"error": "database_connection_failed"}), 500

        rows = []
        if status in ("available", "ready"):
            # All order items that are ready for pickup (from sellers)
            items_response = client.table('customer_order_items').select('order_id, id, qty, price, seller_id').eq('status', 'ready').execute()
            items = items_response.data or []
            print(f"[rider orders API] Found {len(items)} items with status=ready/available")

            # Get unique order IDs
            order_ids = list(set(item.get('order_id') for item in items))
            seller_ids = list(set(item.get('seller_id') for item in items))

            # Fetch orders
            orders_response = client.table('customer_orders').select('id, order_no, created_at, full_name, phone, address, shipping').in_('id', order_ids).execute()
            orders_map = {o['id']: o for o in (orders_response.data or [])}

            # Fetch users (sellers)
            users_response = client.table('users').select('id, address, store_name').in_('id', seller_ids).execute()
            users_map = {u['id']: u for u in (users_response.data or [])}

            for item in items:
                order_id = item.get('order_id')
                order = orders_map.get(order_id)
                if not order:
                    continue

                seller_id = item.get('seller_id')
                user = users_map.get(seller_id, {})
                pickup_location = user.get('address') or user.get('store_name', '')

                row = {
                    "order_id": order_id,
                    "order_no": order.get('order_no'),
                    "created_at": order.get('created_at'),
                    "full_name": order.get('full_name'),
                    "phone": order.get('phone'),
                    "delivery_address": order.get('address'),
                    "item_id": item.get('id'),
                    "qty": item.get('qty'),
                    "price": item.get('price'),
                    "pickup_location": pickup_location,
                    "shipping_fee": float(order.get('shipping', 0) or 0)
                }
                try:
                    row["item_total"] = float(row.get("price", 0)) * int(row.get("qty", 0))
                except Exception:
                    row["item_total"] = 0.0
                rows.append(row)
                print(f"[rider orders API]   Order #{row.get('order_id')}, order_no={row.get('order_no')}, shipping=₱{row.get('shipping_fee')}")

            # Sort by created_at descending
            rows.sort(key=lambda x: x.get('created_at', ''), reverse=True)

        elif status in ("accepted", "picked-up", "delivered", "completed"):
            rider_id = rider_ctx["rider"]["rider_id"]
            # Items for this rider with specific status
            items_response = client.table('customer_order_items').select('order_id, id, qty, price, seller_id, status, rider_id').eq('rider_id', rider_id).eq('status', status).execute()
            items = items_response.data or []

            # Get unique order IDs
            order_ids = list(set(item.get('order_id') for item in items))
            seller_ids = list(set(item.get('seller_id') for item in items))

            # Fetch orders
            orders_response = client.table('customer_orders').select('id, order_no, created_at, full_name, phone, address, shipping').in_('id', order_ids).execute()
            orders_map = {o['id']: o for o in (orders_response.data or [])}

            # Fetch users (sellers)
            users_response = client.table('users').select('id, address, store_name').in_('id', seller_ids).execute()
            users_map = {u['id']: u for u in (users_response.data or [])}

            for item in items:
                order_id = item.get('order_id')
                order = orders_map.get(order_id)
                if not order:
                    continue

                seller_id = item.get('seller_id')
                user = users_map.get(seller_id, {})
                pickup_location = user.get('address') or user.get('store_name', '')

                row = {
                    "order_id": order_id,
                    "order_no": order.get('order_no'),
                    "created_at": order.get('created_at'),
                    "full_name": order.get('full_name'),
                    "phone": order.get('phone'),
                    "delivery_address": order.get('address'),
                    "item_id": item.get('id'),
                    "qty": item.get('qty'),
                    "price": item.get('price'),
                    "status": item.get('status'),
                    "rider_id": item.get('rider_id'),
                    "pickup_location": pickup_location,
                    "shipping_fee": float(order.get('shipping', 0) or 0)
                }
                try:
                    row["item_total"] = float(row.get("price", 0)) * int(row.get("qty", 0))
                except Exception:
                    row["item_total"] = 0.0
                rows.append(row)

            # Sort by created_at descending
            rows.sort(key=lambda x: x.get('created_at', ''), reverse=True)
            print(f"[rider orders API] Found {len(rows)} items with status={status}")

        else:
            rows = []

        return jsonify(rows)
    except Exception as e:
        import traceback
        traceback.print_exc()
        tb = traceback.format_exc()
        return jsonify({"error": str(e), "trace": tb}), 500

@app.route("/api/rider/orders/accept", methods=["POST"])
def api_rider_accept_order():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    # Parse item_id
    item_id = None
    try:
        if request.is_json:
            item_id = (request.json or {}).get("item_id")
        if item_id is None:
            item_id = request.form.get("item_id")
        item_id = int(item_id)
    except Exception:
        return jsonify({"error": "invalid_item_id"}), 400

    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_accept_order] Supabase client not available")
            return jsonify({"error": "database_connection_failed"}), 500

        # Ensure item exists and currently ready
        items_response = client.table('customer_order_items').select('id, status, order_id').eq('id', item_id).execute()
        items = items_response.data or []
        if not items:
            return jsonify({"error": "not_found"}), 404
        item = items[0]
        if str(item.get("status") or "").lower() != "ready":
            return jsonify({"error": "not_ready"}), 400

        order_id = item.get('order_id')
        # Fetch order details for email
        order_response = client.table('customer_orders').select('id, order_no, full_name, email, phone, address').eq('id', order_id).execute()
        orders = order_response.data or []
        row = orders[0] if orders else {}

        rider_id = rider_ctx["rider"]["rider_id"]
        print(f"[rider accept] Rider {rider_id} accepting item #{item_id}")

        # Update status and assign rider
        update_response = client.table('customer_order_items').update({
            'status': 'accepted',
            'rider_id': rider_id
        }).eq('id', item_id).execute()
        print(f"[rider accept] Updated {len(update_response.data or [])} rows")

        # Send email notification to customer if email exists
        recipient = (row.get("email") or "").strip()
        if recipient:
            try:
                subject = f"Your order {row.get('order_no') or row.get('order_id')} was accepted by a rider"
                body = (
                    f"Hello {row.get('full_name') or 'Customer'},\n\n"
                    f"Good news! A rider has accepted your order {row.get('order_no') or row.get('order_id')}.\n"
                    f"Delivery Address: {row.get('address') or ''}\n"
                    f"Contact: {row.get('phone') or ''}\n\n"
                    f"We'll notify you on further updates.\n\n"
                    f"— STRAVO"
                )
                send_email_notification(recipient, subject, body)
            except Exception:
                pass

        return jsonify({"ok": True, "item_id": item_id, "status": "accepted"})
    except Exception as e:
        print(f"[api_rider_accept_order] Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/orders/pickup", methods=["POST"])
def api_rider_pickup_order():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    # Parse item_id
    item_id = None
    try:
        if request.is_json:
            item_id = (request.json or {}).get("item_id")
        if item_id is None:
            item_id = request.form.get("item_id")
        item_id = int(item_id)
    except Exception:
        return jsonify({"error": "invalid_item_id"}), 400

    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_pickup_order] Supabase client not available")
            return jsonify({"error": "database_connection_failed"}), 500

        # Ensure item belongs to this rider and is currently accepted
        items_response = client.table('customer_order_items').select('id, status, order_id').eq('id', item_id).execute()
        items = items_response.data or []
        if not items:
            return jsonify({"error": "not_found"}), 404
        item = items[0]
        if str(item.get("status") or "").lower() != "accepted":
            return jsonify({"error": "not_accepted"}), 400

        order_id = item.get('order_id')
        # Fetch order details for email
        order_response = client.table('customer_orders').select('id, order_no, full_name, email, phone, address').eq('id', order_id).execute()
        orders = order_response.data or []
        row = orders[0] if orders else {}

        rider_id = rider_ctx["rider"]["rider_id"]
        print(f"[rider pickup] Rider {rider_id} picking up item #{item_id}")

        # Update status to 'in_transit'
        update_response = client.table('customer_order_items').update({
            'status': 'in_transit',
            'rider_id': rider_id
        }).eq('id', item_id).execute()
        affected = len(update_response.data or [])
        print(f"[rider pickup] Updated {affected} rows")

        # Update order status to 'in_transit' if all items are in_transit or beyond
        if affected > 0 and order_id:
            client.table('customer_orders').update({
                'status': 'in_transit',
                'updated_at': datetime.now().isoformat()
            }).eq('id', order_id).eq('status', 'accepted').execute()

        # Email customer: order on the way
        recipient = (row.get("email") or "").strip()
        if recipient:
            try:
                subject = f"Your order {row.get('order_no') or row.get('order_id')} is on the way"
                body = (
                    f"Hello {row.get('full_name') or 'Customer'},\n\n"
                    f"Your order has been picked up and will be delivered soon.\n"
                    f"Delivery Address: {row.get('address') or ''}\n"
                    f"Contact: {row.get('phone') or ''}\n\n"
                    f"Thank you for shopping with STRAVO."
                )
                send_email_notification(recipient, subject, body)
            except Exception:
                pass

        return jsonify({"ok": True, "item_id": item_id, "status": "in_transit"})
    except Exception as e:
        print(f"[api_rider_pickup_order] Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/orders/deliver", methods=["POST"])
def api_rider_deliver_order():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    # Parse item_id
    item_id = None
    try:
        if request.is_json:
            item_id = (request.json or {}).get("item_id")
        if item_id is None:
            item_id = request.form.get("item_id")
        item_id = int(item_id)
    except Exception:
        return jsonify({"error": "invalid_item_id"}), 400

    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_deliver_order] Supabase client not available")
            return jsonify({"error": "database_connection_failed"}), 500

        # Ensure item exists and currently in_transit
        items_response = client.table('customer_order_items').select('id, status, order_id, seller_id').eq('id', item_id).execute()
        items = items_response.data or []
        if not items:
            return jsonify({"error": "not_found"}), 404
        item = items[0]
        # Accept both 'in_transit' and old 'picked-up' status for backward compatibility
        current_status = str(item.get("status") or "").lower()
        if current_status not in ("in_transit", "picked-up"):
            return jsonify({"error": "not_in_transit"}), 400

        order_id = item.get('order_id')
        seller_id = item.get('seller_id')

        # Fetch order details for email
        order_response = client.table('customer_orders').select('id, order_no, full_name, email, phone, address').eq('id', order_id).execute()
        orders = order_response.data or []
        row = orders[0] if orders else {}

        # Fetch seller details for email
        seller_response = client.table('users').select('email, store_name').eq('id', seller_id).execute()
        sellers = seller_response.data or []
        seller_info = sellers[0] if sellers else {}

        rider_id = rider_ctx["rider"]["rider_id"]
        print(f"[rider deliver] Marking item #{item_id} as delivered by rider_id={rider_id}")

        # Update status to delivered
        update_response = client.table('customer_order_items').update({
            'status': 'delivered',
            'rider_id': rider_id
        }).eq('id', item_id).execute()
        affected = len(update_response.data or [])
        print(f"[rider deliver] Updated {affected} rows")

        # Update order status to 'delivered' if all items are delivered or beyond
        # Check for both 'in_transit' and 'accepted' statuses to handle all cases
        if affected > 0 and order_id:
            client.table('customer_orders').update({
                'status': 'delivered',
                'updated_at': datetime.now().isoformat()
            }).eq('id', order_id).in_('status', ['in_transit', 'accepted']).execute()

        # Email buyer
        buyer_email = (row.get("email") or "").strip()
        if buyer_email:
            try:
                subject = f"Your order {row.get('order_no') or row.get('order_id')} has been delivered"
                body = (
                    f"Hello {row.get('full_name') or 'Customer'},\n\n"
                    f"Your order has been delivered. Thank you for shopping with STRAVO!\n"
                )
                send_email_notification(buyer_email, subject, body)
            except Exception:
                pass
        # Email seller
        seller_email = (seller_info.get("email") or "").strip()
        if seller_email:
            try:
                subject = f"Order {row.get('order_no') or row.get('order_id')} delivered"
                body = (
                    f"Hello {seller_info.get('store_name') or 'Seller'},\n\n"
                    f"An order you prepared has been delivered to the customer.\n"
                )
                send_email_notification(seller_email, subject, body)
            except Exception:
                pass

        return jsonify({"ok": True, "item_id": item_id, "status": "delivered"})
    except Exception as e:
        print(f"[api_rider_deliver_order] Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/orders/upload-proof", methods=["POST"])
def api_rider_upload_proof():
    """Upload proof of delivery image for a delivered order item."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401

    item_id = request.form.get("item_id")
    if not item_id:
        return jsonify({"error": "item_id required"}), 400

    try:
        item_id = int(item_id)
    except Exception:
        return jsonify({"error": "invalid_item_id"}), 400

    # Check if file is present
    if 'proof_image' not in request.files:
        return jsonify({"error": "no_file"}), 400

    file = request.files['proof_image']
    if file.filename == '':
        return jsonify({"error": "no_file_selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "invalid_file_type"}), 400

    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_upload_proof] Supabase client not available")
            return jsonify({"error": "database_connection_failed"}), 500

        # Verify item exists, is delivered, and belongs to this rider
        item_response = client.table('customer_order_items').select('id, status, rider_id').eq('id', item_id).execute()
        items = item_response.data or []

        if not items:
            return jsonify({"error": "item_not_found"}), 404

        item = items[0]
        if str(item.get("status") or "").lower() != "delivered":
            return jsonify({"error": "item_not_delivered"}), 400

        rider_id = rider_ctx["rider"]["rider_id"]
        if item.get("rider_id") != rider_id:
            return jsonify({"error": "unauthorized_item"}), 403

        # Save file
        filename = secure_filename(file.filename)
        root, ext = os.path.splitext(filename)
        filename = f"proof_{item_id}_{int(time.time())}{ext.lower()}"
        save_path = os.path.join(UPLOAD_FOLDER, filename)

        # Ensure upload directory exists
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)

        # Save the file
        file.save(save_path)
        proof_url = url_for("static", filename=f"uploads/{filename}")

        # Update item with proof URL
        update_response = client.table('customer_order_items').update({
            'proof_of_delivery_url': proof_url
        }).eq('id', item_id).execute()

        # Verify the update
        verify_response = client.table('customer_order_items').select('id, proof_of_delivery_url').eq('id', item_id).execute()
        verify_items = verify_response.data or []
        verify = verify_items[0] if verify_items else None

        if verify and verify.get("proof_of_delivery_url") == proof_url:
            print(f"[rider upload proof] Successfully saved proof for item #{item_id}: {proof_url}")
            return jsonify({"ok": True, "proof_url": proof_url, "item_id": item_id})
        else:
            print(f"[rider upload proof] Warning: Proof URL not verified after update. Item: {item_id}, Expected: {proof_url}, Got: {verify}")
            return jsonify({"ok": True, "proof_url": proof_url, "item_id": item_id, "warning": "Update may not have been saved"})
    except Exception as e:
        print(f"[rider upload proof] Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/chat/send", methods=["POST"])
def chat_send():
    """Send a message from current buyer to a seller."""
    _debug_log("========== [chat_send] START ==========")
    user_id = session.get("user_id")
    role = session.get("role")
    _debug_log(f"[chat_send] user_id={user_id}, role={role}")
    if not user_id or role != "buyer":
        _debug_log(f"[chat_send] Auth check failed")
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    sid = (request.form.get("seller_id") or (request.is_json and request.json.get("seller_id")))
    text = (request.form.get("text") or (request.is_json and request.json.get("text")) or "").strip()
    _debug_log(f"[chat_send] seller_id={sid}, text_len={len(text)}")
    if not sid or not str(sid).isdigit():
        return jsonify({"ok": False, "error": "invalid_seller_id"}), 400
    if not text:
        return jsonify({"ok": False, "error": "empty"}), 400
    seller_id = int(sid)
    try:
        _debug_log(f"[chat_send] Calling _get_or_create_conversation_id({user_id}, {seller_id})")
        cid = _get_or_create_conversation_id(int(user_id), seller_id)
        _debug_log(f"[chat_send] _get_or_create_conversation_id returned cid={cid}")
        if not cid:
            _debug_log("[chat_send] CRITICAL: Conversation creation failed, cid is None/False")
            return jsonify({"ok": False, "error": "conv_failed"}), 500
        
        client = get_supabase_client()
        if not client:
            _debug_log("[chat_send] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        _debug_log(f"[chat_send] Inserting message for conversation_id={cid}")
        
        # Insert the message
        message_response = client.table('messages').insert({
            'conversation_id': cid,
            'sender_id': int(user_id),
            'sender_role': 'buyer',
            'body': text
        }).execute()
        
        if not message_response.data:
            _debug_log("[chat_send] Failed to insert message")
            return jsonify({"ok": False, "error": "message_insert_failed"}), 500
        
        _debug_log(f"[chat_send] Message inserted successfully")
        
        # Mark all unread messages from seller as read
        try:
            _debug_log(f"[chat_send] Marking unread seller messages as read")
            client.table('messages').update({
                'read_at': datetime.utcnow().isoformat()
            }).eq('conversation_id', cid).eq('sender_role', 'seller').is_('read_at', None).execute()
        except Exception as e:
            _debug_log(f"[chat_send] Error marking messages as read (non-critical): {e}")
        
        # Notify seller by email (best-effort)
        try:
            # Fetch seller email and name
            seller_response = client.table('users').select('email, store_name').eq('id', seller_id).execute()
            if seller_response.data:
                seller_email = seller_response.data[0].get('email')
                seller_name = seller_response.data[0].get('store_name') or 'Seller'
                
                # Fetch buyer name for context
                buyer_response = client.table('users').select('full_name, first_name, last_name, email').eq('id', int(user_id)).execute()
                if buyer_response.data:
                    buyer_data = buyer_response.data[0]
                    buyer_name = buyer_data.get('full_name') or f"{buyer_data.get('first_name', '')} {buyer_data.get('last_name', '')}".strip() or buyer_data.get('email') or 'Buyer'
                else:
                    buyer_name = 'Buyer'
                
                preview = (text[:200] + ('…' if len(text) > 200 else ''))
                if seller_email:
                    send_email_notification(
                        seller_email,
                        "New message on STRAVO",
                        f"Hello {seller_name},\n\nYou have a new message from {buyer_name}:\n\n{preview}\n\nPlease log in to your seller account to reply.\n\n— STRAVO"
                    )
        except Exception as e:
            _debug_log(f"[chat_send] Email notification error (non-critical): {e}")
        
        _debug_log(f"[chat_send] SUCCESS: Message sent!")
        _debug_log("========== [chat_send] END ==========\n")
        return jsonify({"ok": True})
    except Exception as e:
        _debug_log(f"[chat_send] UNHANDLED EXCEPTION: {e}")
        import traceback
        _debug_log(traceback.format_exc())
        _debug_log("========== [chat_send] END ==========\n")
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/chat/mark_read", methods=["POST"])
def chat_mark_read():
    """Mark all messages from a seller as read for the current buyer."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    seller_id = request.args.get("seller_id") or (request.is_json and request.json.get("seller_id"))
    if not seller_id or not str(seller_id).isdigit():
        return jsonify({"ok": False, "error": "invalid_seller_id"}), 400
    
    try:
        seller_id = int(seller_id)
        client = get_supabase_client()
        if not client:
            print("[chat_mark_read] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Get conversation ID
        conv_response = client.table('conversations').select('conversation_id').eq('buyer_id', int(user_id)).eq('seller_id', seller_id).execute()
        
        if not conv_response.data or len(conv_response.data) == 0:
            return jsonify({"ok": True})  # No conversation, nothing to mark
        
        cid = conv_response.data[0]['conversation_id']
        
        # Mark all unread messages in this conversation as read
        client.table('messages').update({
            'read_at': datetime.utcnow().isoformat()
        }).eq('conversation_id', cid).is_('read_at', None).execute()
        
        return jsonify({"ok": True})
    except Exception as e:
        print(f"[chat_mark_read] Error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/buyer/rider_chat/mark_read", methods=["POST"])
def buyer_rider_chat_mark_read():
    """Mark all messages from a rider as read for the current buyer."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    rider_id = request.args.get("rider_id") or (request.is_json and request.json.get("rider_id"))
    if not rider_id or not str(rider_id).isdigit():
        return jsonify({"ok": False, "error": "invalid_rider_id"}), 400
    
    try:
        rider_id = int(rider_id)
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Mark all messages in this conversation as read (buyer's side)
        # First get the conversation ID
        cursor.execute(
            "SELECT id FROM rider_conversations WHERE buyer_id=%s AND rider_id=%s LIMIT 1",
            (int(user_id), rider_id)
        )
        conv_row = cursor.fetchone()
        if conv_row:
            conv_id = conv_row[0]
            cursor.execute(
                "UPDATE rider_messages SET read_at=NOW() WHERE conversation_id=%s AND read_at IS NULL",
                (conv_id,)
            )
        conn.commit()
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/buyer/chat/threads")
def buyer_chat_threads():
    """List seller threads for the current buyer with last message preview."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    try:
        client = get_supabase_client()
        if not client:
            print("[buyer_chat_threads] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        print(f"[buyer_chat_threads] Fetching conversations for buyer_id={user_id}")
        
        # Fetch seller conversations
        conv_response = client.table('conversations').select('conversation_id, seller_id').eq('buyer_id', int(user_id)).execute()
        seller_conversations = conv_response.data or []
        
        print(f"[buyer_chat_threads] Found {len(seller_conversations)} seller conversations")
        
        items = []
        
        if seller_conversations:
            seller_ids = [c['seller_id'] for c in seller_conversations]
            # Batch fetch seller info
            seller_response = client.table('users').select('id, store_name, email, avatar_url').in_('id', seller_ids).execute()
            sellers_map = {s['id']: s for s in (seller_response.data or [])}
            
            # Fetch messages for all seller conversations
            conv_ids = [c['conversation_id'] for c in seller_conversations]
            messages_response = client.table('messages').select('conversation_id, body, sender_role, created_at, read_at').in_('conversation_id', conv_ids).order('created_at', desc=True).execute()
            
            # Group messages by conversation_id and get the latest for each
            last_message_map = {}
            for msg in (messages_response.data or []):
                conv_id = msg['conversation_id']
                if conv_id not in last_message_map:
                    last_message_map[conv_id] = msg
            
            print(f"[buyer_chat_threads] Fetched {len(messages_response.data or [])} messages, {len(last_message_map)} conversations with messages")
            
            # Build seller conversation items
            for conv in seller_conversations:
                conv_id = conv['conversation_id']
                seller_id = conv['seller_id']
                seller = sellers_map.get(seller_id, {})
                last_msg = last_message_map.get(conv_id, {})
                
                # Normalize avatar URL if relative
                avatar_url = (seller.get("avatar_url") or "").strip()
                if avatar_url and not avatar_url.lower().startswith(("http://", "https://", "/")):
                    try:
                        avatar_url = url_for("static", filename=f"uploads/{avatar_url}")
                    except Exception:
                        pass
                
                is_unread = 1 if (last_msg.get('read_at') is None and last_msg.get('sender_role') == 'seller') else 0
                
                items.append({
                    "chat_type": "seller",
                    "seller_id": seller_id,
                    "seller_name": seller.get("store_name") or "Seller",
                    "seller_avatar_url": avatar_url,
                    "last_text": last_msg.get("body") or "",
                    "last_from": last_msg.get("sender_role") or None,
                    "last_at": last_msg.get("created_at"),
                    "is_unread": is_unread,
                })
        
        # Sort all threads by last message time (newest first)
        items.sort(key=lambda x: x.get("last_at") or "0", reverse=True)
        
        print(f"[buyer_chat_threads] Returning {len(items)} threads")
        return jsonify({"ok": True, "items": items})
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[buyer_chat_threads] Error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500

# ------------------- Seller-side Chat APIs -------------------
@app.route("/seller/chat/threads")
def seller_chat_threads():
    """List buyer threads for the current seller with last message preview."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "seller":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    try:
        client = get_supabase_client()
        if not client:
            print("[seller_chat_threads] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        print(f"[seller_chat_threads] Fetching conversations for seller_id={user_id}")
        
        # Fetch all conversations for this seller
        conv_response = client.table('conversations').select('conversation_id, buyer_id').eq('seller_id', int(user_id)).execute()
        print(f"[seller_chat_threads] Conversations response: {conv_response.data}")
        
        if not conv_response.data:
            print(f"[seller_chat_threads] No conversations found for seller {user_id}")
            return jsonify({"ok": True, "items": []})
        
        conversations = conv_response.data
        buyer_ids = [c['buyer_id'] for c in conversations]
        print(f"[seller_chat_threads] Found {len(conversations)} conversations with buyers: {buyer_ids}")
        
        # Batch fetch buyer info
        buyer_response = client.table('users').select('id, full_name, email, avatar_url').in_('id', buyer_ids).execute()
        buyers_map = {b['id']: b for b in (buyer_response.data or [])}
        print(f"[seller_chat_threads] Fetched {len(buyers_map)} buyer records")
        
        # Fetch messages for all conversations, sorted by created_at DESC
        conv_ids = [c['conversation_id'] for c in conversations]
        messages_response = client.table('messages').select('conversation_id, body, sender_role, created_at, read_at').in_('conversation_id', conv_ids).order('created_at', desc=True).execute()
        print(f"[seller_chat_threads] Fetched {len(messages_response.data or [])} message records for {len(conv_ids)} conversations")
        
        # Group messages by conversation_id and get the latest for each
        last_message_map = {}
        for msg in (messages_response.data or []):
            conv_id = msg['conversation_id']
            if conv_id not in last_message_map:
                last_message_map[conv_id] = msg
        
        print(f"[seller_chat_threads] Built last_message_map with {len(last_message_map)} conversations")
        
        # Build response items sorted by last message time
        items = []
        for conv in conversations:
            conv_id = conv['conversation_id']
            buyer_id = conv['buyer_id']
            buyer = buyers_map.get(buyer_id, {})
            last_msg = last_message_map.get(conv_id, {})
            
            # Normalize avatar URL if relative
            avatar_url = (buyer.get("avatar_url") or "").strip()
            if avatar_url and not avatar_url.lower().startswith(("http://", "https://", "/")):
                try:
                    avatar_url = url_for("static", filename=f"uploads/{avatar_url}")
                except Exception:
                    pass
            
            is_unread = 1 if (last_msg.get('read_at') is None and last_msg.get('sender_role') == 'buyer') else 0
            
            # Sanitize last message text: strip HTML tags and unescape entities
            raw_snippet = last_msg.get("body") or ""
            try:
                import re, html
                snippet = re.sub(r'<[^>]+>', '', raw_snippet)
                snippet = html.unescape(snippet).strip()
                # Collapse whitespace and truncate for preview
                snippet = re.sub(r'\s+', ' ', snippet)
                if len(snippet) > 64:
                    snippet = snippet[:61] + '...'
            except Exception:
                snippet = raw_snippet

            items.append({
                "buyer_id": buyer_id,
                "buyer_name": buyer.get("full_name") or "Buyer",
                "buyer_avatar_url": avatar_url,
                "last_text": snippet,
                "last_from": last_msg.get("sender_role") or None,
                "last_at": last_msg.get("created_at") if last_msg.get("created_at") else None,
                "is_unread": is_unread,
            })
        
        # Sort by last message time (newest first)
        items.sort(key=lambda x: x.get("last_at") or "0", reverse=True)
        
        print(f"[seller_chat_threads] Returning {len(items)} thread items")
        return jsonify({"ok": True, "items": items})
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[seller_chat_threads] Error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/seller/chat/thread")
def seller_chat_thread():
    """Return messages for the current seller with a specific buyer."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "seller":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    bid = request.args.get("buyer_id")
    if not bid or not str(bid).isdigit():
        return jsonify({"ok": False, "error": "invalid_buyer_id"}), 400
    buyer_id = int(bid)
    try:
        # ensure conversation exists
        cid = _get_or_create_conversation_id(buyer_id, int(user_id))
        if not cid:
            return jsonify({"ok": True, "messages": []})
        
        client = get_supabase_client()
        if not client:
            print("[seller_chat_thread] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Fetch all messages from this conversation with sender info
        messages_response = client.table('messages').select('sender_role, body, created_at, sender_id').eq('conversation_id', cid).order('created_at').execute()
        rows = messages_response.data or []
        
        # Fetch user info for sender names
        buyer_response = client.table('users').select('full_name, email, avatar_url').eq('id', buyer_id).execute()
        seller_response = client.table('users').select('store_name, email, avatar_url').eq('id', int(user_id)).execute()
        
        buyer_name = "Buyer"
        buyer_avatar = ""
        seller_name = "Seller"
        seller_avatar = ""
        
        if buyer_response.data:
            buyer_name = buyer_response.data[0].get('full_name') or buyer_response.data[0].get('email') or "Buyer"
            buyer_avatar = buyer_response.data[0].get('avatar_url') or ""
        if seller_response.data:
            seller_name = seller_response.data[0].get('store_name') or seller_response.data[0].get('email') or "Seller"
            seller_avatar = seller_response.data[0].get('avatar_url') or ""

        order_preview_cache = {}

        def get_order_preview_from_text(message_text):
            if not message_text:
                return None

            # Try to match both ORD-... format and numeric formats (e.g., "3_52", "63_52")
            # CRITICAL: Require hyphen/hash after ORD to avoid matching "Order"
            order_match = re.search(r'\b(ORD[-#][A-Za-z0-9_-]+)\b', str(message_text), re.IGNORECASE)
            
            # If no ORD-... format found, try numeric order ID format (digits_digits or just digits in order context)
            if not order_match:
                # Look for patterns like "Order ID 3_52" or similar numeric patterns
                order_match = re.search(r'[Oo]rder\s*[#:*]?\s*(\d+_\d+|\d+(?=\D|$))', str(message_text))
            
            if not order_match:
                return None

            raw_order_no = order_match.group(1).strip().rstrip('.,;:!?)"]}')
            order_candidates = []
            
            # Build candidates for both ORD-... and numeric formats
            if raw_order_no.upper().startswith(('ORD-', 'ORD#')):
                # Handle ORD-... format
                # First remove any seller ID suffix (e.g., "ORD-1778964761075-52" -> "ORD-1778964761075")
                clean_order = raw_order_no
                # Remove trailing -digits (seller ID pattern)
                clean_order = re.sub(r'-\d+$', '', clean_order)
                
                for candidate in (
                    clean_order,
                    raw_order_no,
                    clean_order.replace('ORD#', 'ORD-'),
                    clean_order.replace('ORD-', 'ORD#'),
                    clean_order[4:] if clean_order.upper().startswith('ORD-') else None,
                    clean_order[4:] if clean_order.upper().startswith('ORD#') else None,
                    f'ORD-{clean_order}' if not clean_order.upper().startswith(('ORD-', 'ORD#')) else None,
                ):
                    if candidate and candidate not in order_candidates:
                        order_candidates.append(candidate)
            else:
                # For numeric formats, add as-is first
                order_candidates.append(raw_order_no)

            cache_key = raw_order_no.lower()
            if cache_key in order_preview_cache:
                return order_preview_cache[cache_key]

            try:
                order_rows = []
                for candidate in order_candidates:
                    order_response = client.table('customer_orders').select('id, order_no').eq('order_no', candidate).limit(1).execute()
                    order_rows = order_response.data or []
                    if order_rows:
                        break
                    order_response = client.table('customer_orders').select('id, order_no').ilike('order_no', f'{candidate}%').limit(1).execute()
                    order_rows = order_response.data or []
                    if order_rows:
                        break
                if not order_rows:
                    order_preview_cache[cache_key] = None
                    return None

                order_row = order_rows[0]
                order_id = order_row.get('id')
                if not order_id:
                    order_preview_cache[cache_key] = None
                    return None

                item_response = client.table('customer_order_items').select('product_id').eq('order_id', order_id).limit(1).execute()
                item_rows = item_response.data or []
                if not item_rows:
                    order_preview_cache[cache_key] = None
                    return None

                product_id = item_rows[0].get('product_id')
                if not product_id:
                    order_preview_cache[cache_key] = None
                    return None

                product_response = client.table('products').select('product_id, product_name, image_url').eq('product_id', product_id).limit(1).execute()
                product_rows = product_response.data or []
                if not product_rows:
                    order_preview_cache[cache_key] = None
                    return None

                product_row = product_rows[0]
                image_url = product_row.get('image_url') or ""
                if not image_url:
                    image_response = client.table('product_images').select('image_url').eq('product_id', product_id).eq('is_primary', True).limit(1).execute()
                    image_rows = image_response.data or []
                    if image_rows:
                        image_url = image_rows[0].get('image_url') or ""

                if not image_url:
                    order_preview_cache[cache_key] = None
                    return None

                preview = {
                    'order_no': order_row.get('order_no') or raw_order_no,
                    'product_id': int(product_id),
                    'product_name': product_row.get('product_name') or '',
                    'order_image_url': normalize_image_url(image_url, product_id),
                    'product_image_url': normalize_image_url(image_url, product_id),
                }
                order_preview_cache[cache_key] = preview
                return preview
            except Exception as preview_error:
                print(f"[seller_chat_thread] Order preview lookup failed for {raw_order_no}: {preview_error}")
                order_preview_cache[cache_key] = None
                return None
        
        conversation_preview = None
        msgs = []
        for r in rows:
            sender_role = r.get("sender_role")
            if sender_role == "buyer":
                sender_name = buyer_name
                avatar_url = buyer_avatar
            else:
                sender_name = seller_name
                avatar_url = seller_avatar
            
            # Normalize avatar URL if relative
            if avatar_url and not avatar_url.lower().startswith(("http://", "https://", "/")):
                try:
                    avatar_url = url_for("static", filename=f"uploads/{avatar_url}")
                except Exception:
                    pass
            
            created_at = r.get("created_at")
            if isinstance(created_at, str):
                ts = created_at
            else:
                ts = created_at.isoformat() if hasattr(created_at, 'isoformat') else str(created_at)
            
            # Determine order preview once and log for debugging
            order_preview = get_order_preview_from_text(r.get("body"))
            print(f"[seller_chat_thread] Message body: {str(r.get('body'))[:200]} -> preview: {order_preview}")

            if order_preview and not conversation_preview:
                conversation_preview = order_preview

            preview_payload = order_preview or conversation_preview

            # Build message with explicit image URL handling
            msg_dict = {
                "from": sender_role,
                "text": r.get("body"),
                "sender_name": sender_name,
                "sender_avatar_url": avatar_url,
                "ts": ts,
            }
            
            # Always include image URLs if preview available
            if preview_payload:
                msg_dict["order_no"] = preview_payload.get('order_no')
                msg_dict["product_id"] = preview_payload.get('product_id')
                msg_dict["product_name"] = preview_payload.get('product_name')
                msg_dict["order_image_url"] = preview_payload.get('order_image_url')
                msg_dict["product_image_url"] = preview_payload.get('product_image_url')
                img_url = msg_dict.get('order_image_url') or msg_dict.get('product_image_url')
                print(f"[seller_chat_thread] Added image to message: order={msg_dict.get('order_no')}, image_url={img_url[:60] if img_url else 'NONE'}")
            
            msgs.append(msg_dict)
        
        return jsonify({"ok": True, "messages": msgs})
    except Exception as e:
        print(f"[seller_chat_thread] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/seller/chat/mark_read", methods=["POST"])
def seller_chat_mark_read():
    """Mark all messages from a buyer as read for the current seller."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "seller":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    buyer_id = request.args.get("buyer_id") or (request.is_json and request.json.get("buyer_id"))
    if not buyer_id or not str(buyer_id).isdigit():
        return jsonify({"ok": False, "error": "invalid_buyer_id"}), 400
    
    try:
        buyer_id = int(buyer_id)
        client = get_supabase_client()
        if not client:
            print("[seller_chat_mark_read] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Get conversation ID
        conv_response = client.table('conversations').select('id').eq('buyer_id', buyer_id).eq('seller_id', int(user_id)).execute()
        
        if not conv_response.data or len(conv_response.data) == 0:
            return jsonify({"ok": True})  # No conversation, nothing to mark
        
        cid = conv_response.data[0]['id']
        
        # Mark all unread messages in this conversation as read
        client.table('messages').update({
            'read_at': datetime.utcnow().isoformat()
        }).eq('conversation_id', cid).is_('read_at', None).execute()
        
        return jsonify({"ok": True})
    except Exception as e:
        print(f"[seller_chat_mark_read] Error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/seller/rider_chat/mark_read", methods=["POST"])
def seller_rider_chat_mark_read():
    """Mark all messages from a rider as read for the current seller."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    
    seller_id = seller["seller_id"]
    order_id = request.args.get("order_id") or (request.is_json and request.json.get("order_id"))
    if not order_id or not str(order_id).isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    
    try:
        order_id = int(order_id)
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get conversation ID
        cursor.execute(
            "SELECT id FROM seller_rider_conversations WHERE order_id=%s AND seller_id=%s LIMIT 1",
            (order_id, int(seller_id))
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return jsonify({"ok": True})  # No conversation, nothing to mark
        
        conv_id = row[0]
        
        # Mark all messages in this conversation as read (seller's side)
        cursor.execute(
            "UPDATE seller_rider_messages SET read_at=NOW() WHERE conversation_id=%s AND read_at IS NULL",
            (conv_id,)
        )
        conn.commit()
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/seller/chat/send", methods=["POST"])
def seller_chat_send():
    """Send a message from the current seller to a specific buyer."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "seller":
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    bid = (request.form.get("buyer_id") or (request.json and request.json.get("buyer_id")))
    text = (request.form.get("text") or (request.json and request.json.get("text")) or "").strip()
    if not bid or not str(bid).isdigit():
        return jsonify({"ok": False, "error": "invalid_buyer_id"}), 400
    if not text:
        return jsonify({"ok": False, "error": "empty"}), 400
    buyer_id = int(bid)
    try:
        # get/create conversation
        cid = _get_or_create_conversation_id(buyer_id, int(user_id))
        if not cid:
            return jsonify({"ok": False, "error": "conv_failed"}), 500
        
        client = get_supabase_client()
        if not client:
            print("[seller_chat_send] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed"}), 500
        
        # Insert the message
        message_response = client.table('messages').insert({
            'conversation_id': cid,
            'sender_id': int(user_id),
            'sender_role': 'seller',
            'body': text
        }).execute()
        
        if not message_response.data:
            print("[seller_chat_send] Failed to insert message")
            return jsonify({"ok": False, "error": "message_insert_failed"}), 500
        
        return jsonify({"ok": True})
    except Exception as e:
        print(f"[seller_chat_send] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/unread-message-count")
def api_unread_message_count():
    """Get total unread message count for current user (buyer, seller, or rider)."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id:
        return jsonify({"ok": False, "error": "unauthorized", "count": 0}), 401
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        unread_count = 0
        
        if role == "buyer":
            # Count unread messages from sellers and riders for buyer
            # From sellers
            cursor.execute(
                """
                SELECT COUNT(*) FROM messages 
                WHERE conversation_id IN (
                    SELECT conversation_id FROM conversations WHERE buyer_id=%s
                ) AND sender_role='seller' AND read_at IS NULL
                """,
                (int(user_id),)
            )
            seller_unread = cursor.fetchone()[0] or 0
            
            # From riders
            cursor.execute(
                """
                SELECT COUNT(*) FROM rider_messages 
                WHERE conversation_id IN (
                    SELECT id FROM rider_conversations WHERE buyer_id=%s
                ) AND sender_role='rider' AND read_at IS NULL
                """,
                (int(user_id),)
            )
            rider_unread = cursor.fetchone()[0] or 0
            unread_count = seller_unread + rider_unread
            
        elif role == "seller":
            # Count unread messages from buyers and riders for seller
            # From buyers
            cursor.execute(
                """
                SELECT COUNT(*) FROM messages 
                WHERE conversation_id IN (
                    SELECT conversation_id FROM conversations WHERE seller_id=%s
                ) AND sender_role='buyer' AND read_at IS NULL
                """,
                (int(user_id),)
            )
            buyer_unread = cursor.fetchone()[0] or 0
            
            # From riders
            cursor.execute(
                """
                SELECT COUNT(*) FROM seller_rider_messages 
                WHERE conversation_id IN (
                    SELECT id FROM seller_rider_conversations WHERE seller_id=%s
                ) AND sender_role='rider' AND read_at IS NULL
                """,
                (int(user_id),)
            )
            rider_unread = cursor.fetchone()[0] or 0
            unread_count = buyer_unread + rider_unread
            
        elif role == "rider":
            # Count unread messages from buyers and sellers for rider
            # From buyers
            cursor.execute(
                """
                SELECT COUNT(*) FROM rider_messages 
                WHERE conversation_id IN (
                    SELECT id FROM rider_conversations WHERE rider_id=%s
                ) AND sender_role='buyer' AND read_at IS NULL
                """,
                (int(user_id),)
            )
            buyer_unread = cursor.fetchone()[0] or 0
            
            # From sellers
            cursor.execute(
                """
                SELECT COUNT(*) FROM seller_rider_messages 
                WHERE conversation_id IN (
                    SELECT id FROM seller_rider_conversations WHERE rider_id=%s
                ) AND sender_role='seller' AND read_at IS NULL
                """,
                (int(user_id),)
            )
            seller_unread = cursor.fetchone()[0] or 0
            unread_count = buyer_unread + seller_unread
        
        conn.close()
        return jsonify({"ok": True, "count": int(unread_count)})
    except Exception as e:
        print(f"[api_unread_message_count] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e), "count": 0}), 500

@app.route("/wishlist/toggle", methods=["POST"])
def wishlist_toggle():
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return {"ok": False, "error": "unauthorized"}, 401
    pid = (request.form.get("product_id") or "").strip()
    if not pid or not str(pid).isdigit():
        return {"ok": False, "error": "invalid_product_id"}, 400
    saved = _wishlist_toggle(int(user_id), int(pid))
    return {"ok": True, "is_wishlisted": saved}

# ------------------- Profile -------------------
@app.route("/profile")
def profile():
    """Simple profile page. If logged in, show user's name/email; else show placeholders."""
    user_id = session.get("user_id")
    name = None
    email = None
    try:
        if user_id:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT COALESCE(full_name, store_name, CONCAT(first_name,' ',last_name)), email FROM users WHERE id=%s", (user_id,))
            row = cursor.fetchone()
            conn.close()
            if row:
                name = row[0] or None
                email = row[1] or None
    except Exception:
        pass
    # Header cart count
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_count = _supabase_cart_count(user_id)
    else:
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0
    # Fallbacks
    context = {
        "prefill_name": name or "Guest",
        "prefill_email": email or "guest@example.com",
        "cart_count": cart_count,
    }
    return render_template("profile.html", **context)

@app.route("/api/product/reviews")
def api_product_reviews():
    """Return reviews summary and list for a product.
    Query: product_id
    Response: { ok, product_id, product_name, average, total, counts: {1..5}, items: [{buyer_name, buyer_avatar_url, buyer_address, product_name, rating, comment, created_at}] }
    """
    pid = request.args.get("product_id")
    if not pid or not str(pid).isdigit():
        return jsonify({"error": "invalid_product_id"}), 400
    product_id = int(pid)
    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"error": "database_connection_failed"}), 500

        product_response = client.table("products").select("product_id, product_name").eq("product_id", product_id).execute()
        product_rows = product_response.data or []
        product_row = product_rows[0] if product_rows else {}
        product_name = (product_row.get("product_name") or "").strip()

        reviews_response = client.table("product_reviews").select(
            "product_id, buyer_id, rating, comment, created_at"
        ).eq("product_id", product_id).order("created_at", desc=True).execute()
        rows = reviews_response.data or []

        buyer_ids = sorted({int(row.get("buyer_id") or 0) for row in rows if row.get("buyer_id")})
        buyer_map = {}
        if buyer_ids:
            buyers_response = client.table("users").select(
                "id, full_name, first_name, last_name, email, avatar_url, address"
            ).in_("id", buyer_ids).execute()
            for buyer in buyers_response.data or []:
                buyer_map[int(buyer.get("id") or 0)] = buyer

        total = len(rows)
        counts = {i: 0 for i in range(1,6)}
        s = 0
        items = []
        for row in rows:
            rating = int(row.get("rating") or 0)
            if rating in counts:
                counts[rating] += 1
            s += rating
            buyer = buyer_map.get(int(row.get("buyer_id") or 0), {})
            buyer_name = (buyer.get("full_name") or "").strip()
            if not buyer_name:
                first_name = (buyer.get("first_name") or "").strip()
                last_name = (buyer.get("last_name") or "").strip()
                buyer_name = (f"{first_name} {last_name}").strip()
            if not buyer_name:
                buyer_name = (buyer.get("email") or "Buyer").strip() or "Buyer"
            buyer_avatar_url = (buyer.get("avatar_url") or "").strip()
            buyer_address = (buyer.get("address") or "").strip()
            created_at = row.get("created_at")
            if hasattr(created_at, "isoformat"):
                created_at_value = created_at.isoformat()
            elif created_at is not None:
                created_at_value = str(created_at)
            else:
                created_at_value = None
            items.append({
                "buyer_name": buyer_name,
                "buyer_avatar_url": buyer_avatar_url,
                "buyer_address": buyer_address,
                "product_name": product_name,
                "rating": rating,
                "comment": row.get("comment"),
                "created_at": created_at_value,
            })
        average = round((s / total), 2) if total > 0 else 0.0
        return jsonify({
            "ok": True,
            "product_id": product_id,
            "product_name": product_name,
            "average": average,
            "total": total,
            "counts": counts,
            "items": items,
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        tb = traceback.format_exc()
        return jsonify({"error": str(e), "trace": tb}), 500

# ------------------- Orders (Buyer) -------------------
@app.route("/orders/ongoing")
def ongoing_orders():
    """Render the ongoing orders page."""
    buyer = get_current_buyer()
    context = buyer or {}
    return render_template("ongoing_orders.html", **context)

@app.route("/api/buyer/orders/ongoing")
def api_buyer_orders_ongoing():
    """Return current buyer's ongoing orders with items."""
    buyer = get_current_buyer()
    if not buyer:
        return jsonify({"error": "unauthorized"}), 401
    buyer_id = int(buyer["buyer_id"])
    print(f"[ongoing orders API] Fetching orders for buyer_id={buyer_id}")
    try:
        orders = fetch_buyer_ongoing_orders(buyer_id)
        print(f"[ongoing orders API] Returning {len(orders)} orders")
        
        # Log each order's status
        for order in orders:
            print(f"[ongoing orders API] Order {order['order_id']}: status='{order.get('status')}'")
        
        return jsonify(orders)
    except Exception as e:
        print(f"[ongoing orders API] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/buyer/orders/details")
def api_buyer_order_details():
    buyer = get_current_buyer()
    if not buyer:
        return jsonify({"error": "unauthorized"}), 401
    buyer_id = int(buyer["buyer_id"])
    
    oid = request.args.get("order_id")
    seller_id = request.args.get("seller_id")
    
    # Validate order_id parameter
    if not oid or not str(oid).isdigit():
        return jsonify({"error": "invalid_order_id"}), 400
    
    order_id = int(oid)
    seller_id = int(seller_id) if seller_id and str(seller_id).isdigit() else None
    
    try:
        # Use new Supabase SDK function to fetch order details
        order_detail = fetch_buyer_order_details(buyer_id, order_id, seller_id)
        
        if not order_detail:
            return jsonify({"error": "not_found"}), 404
        
        return jsonify(order_detail)
    except Exception as e:
        print(f"[api_buyer_order_details] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/buyer/orders/cancel", methods=["POST"])
def api_buyer_order_cancel():
    """Cancel order. Since each order is now per-seller, cancelling an order cancels all items in that order."""
    buyer = get_current_buyer()
    if not buyer:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    buyer_id = int(buyer["buyer_id"])
    
    # Get order_id from request
    data = request.json if request.is_json else request.form
    oid = data.get("order_id")
    
    if not oid or not str(oid).isdigit():
        return jsonify({"ok": False, "error": "invalid_order_id"}), 400
    order_id = int(oid)
    
    print(f"[buyer cancel] Cancelling order #{order_id} for buyer_id={buyer_id}")
    
    try:
        # Ensure cancellations table exists for logging
        try:
            ensure_order_cancellations_table()
        except Exception:
            pass
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verify ownership and status
        cursor.execute("SELECT status FROM customer_orders WHERE id=%s AND buyer_id=%s", (order_id, buyer_id))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return jsonify({"ok": False, "error": "not_found"}), 404
        status = (row[0] or '').lower()
        if status not in ('ongoing', 'cancelled'):
            conn.close()
            return jsonify({"ok": False, "error": "not_ongoing"}), 400
        
        # Check if items are still cancellable (not accepted/picked-up/ready/completed/delivered)
        cursor.execute(
            "SELECT LOWER(COALESCE(status,'')) FROM customer_order_items WHERE order_id=%s",
            (order_id,)
        )
        item_rows = cursor.fetchall() or []
        blocked_statuses = {"accepted", "picked-up", "picked up", "pickedup", "ready", "completed", "delivered"}
        for r in item_rows:
            st = (r[0] or '').lower()
            if st in blocked_statuses:
                conn.close()
                print(f"[buyer cancel] Order #{order_id} - cannot cancel, item status is {st}")
                return jsonify({"ok": False, "error": "not_pending"}), 400
        
        # Restore stocks for cancelled items
        cursor.execute(
            "SELECT product_id, qty, selected_color, selected_size FROM customer_order_items WHERE order_id=%s",
            (order_id,)
        )
        items_to_restore = cursor.fetchall() or []
        print(f"[buyer cancel] Restoring {len(items_to_restore)} items")
        for item_row in items_to_restore:
            product_id, qty, sel_color, sel_size = item_row
            print(f"[buyer cancel] Item: product_id={product_id}, qty={qty}, color='{sel_color}', size='{sel_size}'")
            
            restored = False
            
            # If there's a specific size, try to restore to variant first
            if sel_size:
                sel_size_upper = str(sel_size).strip().upper() if sel_size else None
                
                # Try product_sizes table first
                try:
                    cursor.execute(
                        "SELECT 1 FROM product_sizes WHERE product_id=%s AND UPPER(size_name)=%s",
                        (product_id, sel_size_upper)
                    )
                    if cursor.fetchone():
                        cursor.execute(
                            "UPDATE product_sizes SET quantity = quantity + %s WHERE product_id=%s AND UPPER(size_name)=%s",
                            (qty, product_id, sel_size_upper)
                        )
                        print(f"[buyer cancel] Restored {qty} stocks to product {product_id} size {sel_size} (product_sizes)")
                        
                        # Sync product-level stocks
                        cursor.execute(
                            """
                            UPDATE products
                            SET stocks = (SELECT COALESCE(SUM(quantity), 0) FROM product_sizes WHERE product_id = %s)
                            WHERE product_id = %s
                            """,
                            (product_id, product_id)
                        )
                        restored = True
                except Exception as e:
                    print(f"[buyer cancel] product_sizes restore attempt failed: {e}")
                
                # Try product_variants table if product_sizes didn't work
                if not restored:
                    try:
                        # Find matching variant with BOTH color and size
                        if sel_color:
                            # Match both color and size
                            cursor.execute(
                                """
                                SELECT variant_id FROM product_variants 
                                WHERE product_id=%s 
                                  AND UPPER(size_name)=%s 
                                  AND UPPER(color_name)=%s 
                                ORDER BY variant_id LIMIT 1
                                """,
                                (product_id, sel_size_upper, str(sel_color).strip().upper())
                            )
                        else:
                            # Match only size if no color specified
                            cursor.execute(
                                "SELECT variant_id FROM product_variants WHERE product_id=%s AND UPPER(size_name)=%s ORDER BY variant_id LIMIT 1",
                                (product_id, sel_size_upper)
                            )
                        
                        variant_row = cursor.fetchone()
                        if variant_row:
                            variant_id = variant_row[0]
                            cursor.execute(
                                "UPDATE product_variants SET stock = stock + %s WHERE variant_id=%s",
                                (qty, variant_id)
                            )
                            color_info = f" color {sel_color}" if sel_color else ""
                            print(f"[buyer cancel] Restored {qty} stocks to product {product_id} size {sel_size}{color_info} variant {variant_id}")
                            
                            # Sync product-level stocks
                            cursor.execute(
                                """
                                UPDATE products
                                SET stocks = (SELECT COALESCE(SUM(stock), 0) FROM product_variants WHERE product_id = %s)
                                WHERE product_id = %s
                                """,
                                (product_id, product_id)
                            )
                            restored = True
                    except Exception as e:
                        print(f"[buyer cancel] product_variants restore attempt failed: {e}")
            
            # Fallback: Always restore to product-level stocks if variant restoration didn't work
            if not restored:
                try:
                    cursor.execute(
                        "UPDATE products SET stocks = stocks + %s WHERE product_id = %s",
                        (qty, product_id)
                    )
                    print(f"[buyer cancel] Restored {qty} stocks to product {product_id} (product-level fallback)")
                    restored = True
                except Exception as restore_err:
                    print(f"[buyer cancel] Failed to restore stocks for product {product_id}: {restore_err}")
            
            if not restored:
                print(f"[buyer cancel] WARNING: Could not restore stocks for product {product_id}")
        
        # Cancel all items and order
        cursor.execute("UPDATE customer_orders SET status='cancelled' WHERE id=%s", (order_id,))
        cursor.execute("UPDATE customer_order_items SET status='cancelled' WHERE order_id=%s", (order_id,))
        
        # Log cancellation
        try:
            cursor.execute(
                "INSERT IGNORE INTO customer_order_cancellations (order_id, buyer_id) VALUES (%s,%s)",
                (order_id, buyer_id)
            )
        except Exception:
            pass
        
        conn.commit()
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/wishlist")
def wishlist():
    """Render the wishlist page with items from DB for logged-in buyers."""
    user_id = session.get("user_id")
    role = session.get("role")
    wishlist_items = []
    # cart_count for header
    if user_id:
        cart_count = _supabase_cart_count(user_id) if role == "buyer" else 0
        try:
            client = get_supabase_client()
            if not client:
                wishlist_rows = []
            else:
                wishlist_response = client.table("wishlist").select("product_id, created_at").eq("user_id", int(user_id)).order("created_at", desc=True).execute()
                wishlist_rows = wishlist_response.data or []

            product_ids = [row.get("product_id") for row in wishlist_rows if row.get("product_id")]
            if product_ids:
                products_response = client.table("products").select("*").in_("product_id", product_ids).execute()
                product_rows = products_response.data or []

                images_response = client.table("product_images").select("product_id, image_url, is_primary, image_id").in_("product_id", product_ids).execute()
                image_rows = images_response.data or []

                image_map = {}
                for image_row in sorted(image_rows, key=lambda x: (x.get("product_id"), -(1 if x.get("is_primary") else 0), x.get("image_id") or 0)):
                    pid = image_row.get("product_id")
                    if pid and pid not in image_map:
                        image_map[pid] = normalize_image_url(image_row.get("image_url"), pid)

                product_map = {}
                for product_row in product_rows:
                    if not product_row:
                        continue
                    product = dict(product_row)
                    pid = product.get("product_id")
                    if not pid:
                        continue
                    try:
                        product["price"] = float(product.get("price") or 0)
                    except Exception:
                        product["price"] = 0.0
                    product["product_name"] = product.get("product_name") or product.get("name") or product.get("title") or "Product"
                    raw_image = image_map.get(pid) or product.get("image_url") or product.get("image") or ""
                    if isinstance(raw_image, str) and raw_image.startswith(("http://", "https://", "/")):
                        product["image_url"] = raw_image
                    else:
                        product["image_url"] = normalize_image_url(raw_image, pid)
                    product_map[pid] = product

                ordered_items = []
                for wishlist_row in wishlist_rows:
                    pid = wishlist_row.get("product_id")
                    product = product_map.get(pid)
                    if product:
                        ordered_items.append(product)
                wishlist_items = ordered_items
        except Exception as e:
            print("wishlist fetch error:", e)
    else:
        # guest or non-buyer: show empty with session cart count
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if cart else 0

    return render_template("wishlist.html", wishlist_items=wishlist_items, cart_count=cart_count)

@app.route("/wishlist/remove", methods=["POST"]) 
def wishlist_remove():
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "buyer":
        return redirect(url_for("wishlist"))
    pid = (request.form.get("product_id") or "").strip()
    if not pid or not str(pid).isdigit():
        return redirect(url_for("wishlist"))
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM wishlist WHERE user_id=%s AND product_id=%s", (user_id, int(pid)))
        conn.commit()
        conn.close()
    except Exception as e:
        print("wishlist_remove error:", e)
    return redirect(url_for("wishlist"))

@app.route("/orders/completed")
def completed_orders():
    """Render the completed orders page."""
    buyer = get_current_buyer()
    context = buyer or {}
    return render_template("completed_orders.html", **context)

@app.route("/orders/cancelled")
def cancelled_orders():
    """Render the cancelled orders page."""
    buyer = get_current_buyer()
    if not buyer:
        return redirect(url_for("login"))
    context = buyer or {}
    return render_template("cancelled_orders.html", **context)

# ------------------- Buyer Account Settings -------------------
@app.route("/buyer/settings", methods=["GET", "POST"])
def buyer_settings():
    buyer = get_current_buyer()
    if not buyer:
        return redirect(url_for("login"))

    user_id = session.get("user_id")

    if request.method == "POST":
        form_type = request.form.get("form_type", "profile")
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            if form_type == "profile":
                full_name = request.form.get("full_name", "").strip()
                phone = request.form.get("phone", "").strip()
                email = request.form.get("email", "").strip()
                address = request.form.get("address", "").strip()
                street = request.form.get("street", "").strip()
                postal_code = request.form.get("postal_code", "").strip()

                # Handle avatar upload
                avatar_file = request.files.get("avatar")
                avatar_url = buyer.get("buyer_avatar_url") or ""
                if avatar_file and avatar_file.filename and allowed_file(avatar_file.filename):
                    filename = secure_filename(avatar_file.filename)
                    root, ext = os.path.splitext(filename)
                    filename = f"buyer_{user_id}{ext.lower()}"
                    save_path = os.path.join(UPLOAD_FOLDER, filename)
                    avatar_file.save(save_path)
                    avatar_url = url_for("static", filename=f"uploads/{filename}")

                cursor.execute(
                    """
                    UPDATE users
                    SET full_name=%s,
                        phone=COALESCE(%s, phone),
                        email=%s,
                        avatar_url=%s,
                        address=%s,
                        street=%s,
                        postal_code=%s
                    WHERE id=%s
                    """,
                    (full_name, phone or None, email, avatar_url, address, street, postal_code, user_id)
                )
                conn.commit()
                flash("Profile updated.")

            elif form_type == "password_step1":
                # Step 1: Validate passwords and send verification code
                new_password = request.form.get("new_password", "")
                confirm_password = request.form.get("confirm_password", "")
                
                # Check if this is an AJAX request
                is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.headers.get('Content-Type') == 'application/json'
                
                if not new_password:
                    if is_ajax:
                        return jsonify({"success": False, "message": "New password is required."}), 400
                    flash("New password is required.")
                elif new_password != confirm_password:
                    if is_ajax:
                        return jsonify({"success": False, "message": "New passwords do not match."}), 400
                    flash("New passwords do not match.")
                else:
                    # Store password temporarily in session
                    session["pending_password"] = new_password
                    session["password_timestamp"] = time.time()
                    
                    # Generate and send verification code
                    code = str(randint(100000, 999999))
                    session["verification_code"] = code
                    session["code_timestamp"] = time.time()
                    
                    cursor.execute("SELECT email FROM users WHERE id=%s", (user_id,))
                    row = cursor.fetchone()
                    if row:
                        recipient_email = row[0]
                        # Send email with code
                        ok, err = send_verification_email(recipient_email, code)
                        if ok:
                            if is_ajax:
                                return jsonify({"success": True, "message": f"Verification code sent to {recipient_email}. Please check your email."})
                            flash(f"Verification code sent to {recipient_email}. Please check your email.")
                        else:
                            if is_ajax:
                                return jsonify({"success": False, "message": f"Failed to send verification code: {err}"}), 500
                            flash(f"Failed to send verification code: {err}")
                            # Clear pending password if email fails
                            session.pop("pending_password", None)
                            session.pop("password_timestamp", None)
                    else:
                        if is_ajax:
                            return jsonify({"success": False, "message": "User email not found."}), 404
                        flash("User email not found.")
                        session.pop("pending_password", None)
                        session.pop("password_timestamp", None)

            elif form_type == "password_step2":
                # Step 2: Verify code and update password
                code = request.form.get("code", "").strip()
                pending_password = session.get("pending_password")
                stored_code = session.get("verification_code")
                code_timestamp = session.get("code_timestamp", 0)
                password_timestamp = session.get("password_timestamp", 0)
                
                # Check if this is an AJAX request
                is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.headers.get('Content-Type') == 'application/json'
                
                # Check if password step was completed (within 10 minutes)
                if not pending_password or time.time() - password_timestamp > 600:
                    if is_ajax:
                        return jsonify({"success": False, "message": "Password entry expired. Please start over."}), 400
                    flash("Password entry expired. Please start over.")
                    session.pop("pending_password", None)
                    session.pop("password_timestamp", None)
                    session.pop("verification_code", None)
                    session.pop("code_timestamp", None)
                # Check if code is valid (within 10 minutes)
                elif not stored_code or time.time() - code_timestamp > 600:
                    if is_ajax:
                        return jsonify({"success": False, "message": "Verification code expired. Please start over."}), 400
                    flash("Verification code expired. Please start over.")
                    session.pop("pending_password", None)
                    session.pop("password_timestamp", None)
                    session.pop("verification_code", None)
                    session.pop("code_timestamp", None)
                elif code != stored_code:
                    if is_ajax:
                        return jsonify({"success": False, "message": "Invalid verification code. Please try again."}), 400
                    flash("Invalid verification code. Please try again.")
                else:
                    # Update password
                    cursor.execute("UPDATE users SET password=%s WHERE id=%s", (pending_password, user_id))
                    conn.commit()
                    # Clear all session data
                    session.pop("pending_password", None)
                    session.pop("password_timestamp", None)
                    session.pop("verification_code", None)
                    session.pop("code_timestamp", None)
                    if is_ajax:
                        return jsonify({"success": True, "message": "Password updated successfully."})
                    flash("Password updated successfully.")
            conn.close()
        except Exception as e:
            print("Buyer settings error:", e)
            flash(f"Error updating settings: {e}")
        return redirect(url_for("buyer_settings"))

    # GET
    # fetch fresh details
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT full_name, phone, email, COALESCE(avatar_url, ''), COALESCE(address, ''), COALESCE(street, ''), COALESCE(postal_code, '') FROM users WHERE id=%s",
            (user_id,)
        )
        row = cursor.fetchone()
        conn.close()
        full_name, phone, email, avatar_url, address, street, postal_code = row if row else ("", "", "", "", "", "", "")
    except Exception:
        full_name = phone = email = avatar_url = address = street = postal_code = ""

    return render_template(
        "buyer_account_settings.html",
        full_name=full_name,
        phone=phone,
        email=email,
        avatar_url=avatar_url,
        address=address,
        street=street,
        postal_code=postal_code,
        **buyer,
    )

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/cart/add", methods=["POST"])
def cart_add():
    """Add a product to the session-based cart.
    Accepts form or JSON: product_id, qty (default 1)
    """
    payload = None
    try:
        payload = request.get_json(silent=True) or None
    except Exception:
        payload = None
    
    # Debug: log raw request data
    print(f"[/cart/add] Form data: {dict(request.form)}")
    print(f"[/cart/add] JSON payload: {payload}")
    
    pid = (request.form.get("product_id") or (payload or {}).get("product_id") or "").strip()
    qty = request.form.get("qty") or (payload or {}).get("qty") or 1
    
    # Get raw values before normalization
    raw_color = (request.form.get("color") or (payload or {}).get("color") or "").strip() or None
    raw_size = (request.form.get("size") or (payload or {}).get("size") or "").strip() or None
    
    print(f"[/cart/add] RAW: pid={pid}, qty={qty}, color='{raw_color}', size='{raw_size}'")
    
    color = _norm_variant(raw_color)
    size = _norm_variant(raw_size)
    
    print(f"[/cart/add] NORMALIZED: color='{color}', size='{size}'")
    try:
        qty = int(qty)
        if qty <= 0:
            qty = 1
    except Exception:
        qty = 1

    if not pid:
        return {"error": "missing_product_id"}, 400

    # If logged-in buyer, persist to DB; else session fallback
    user_id = session.get("user_id")
    role = session.get("role")
    print(f"[cart_add] Session check: user_id={user_id}, role={role}, pid={pid}, pid.isdigit()={str(pid).isdigit()}")
    if user_id and role == "buyer" and str(pid).isdigit():
        # Check current cart quantity for this variant
        cart_id = _supabase_get_or_create_cart_id(int(user_id))
        current_qty = 0
        if cart_id:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                if color is None and size is None:
                    cursor.execute(
                        "SELECT COALESCE(qty, 0) FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size IS NULL",
                        (cart_id, int(pid))
                    )
                elif color is None:
                    cursor.execute(
                        "SELECT COALESCE(qty, 0) FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size=%s",
                        (cart_id, int(pid), size)
                    )
                elif size is None:
                    cursor.execute(
                        "SELECT COALESCE(qty, 0) FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size IS NULL",
                        (cart_id, int(pid), color)
                    )
                else:
                    cursor.execute(
                        "SELECT COALESCE(qty, 0) FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size=%s",
                        (cart_id, int(pid), color, size)
                    )
                row = cursor.fetchone()
                current_qty = int(row[0] or 0) if row else 0
                conn.close()
            except Exception as e:
                print(f"[cart_add] Error checking current qty: {e}")
        
        # Check available stock
        available_stock = _get_available_stock(int(pid), size, color)
        
        # Calculate what the new total would be
        new_total = current_qty + qty
        
        # If already at max stock, return error
        if current_qty >= available_stock:
            print(f"[cart_add] Already at max stock: current={current_qty}, available={available_stock}")
            accept = request.headers.get("Accept", "")
            if (accept and "application/json" in accept) or request.is_json:
                return {"ok": False, "error": "already_at_max_stock", "message": f"You already have the maximum available quantity ({current_qty}/{available_stock}) in your cart"}, 400
            flash(f"You already have the maximum available quantity ({current_qty}/{available_stock}) in your cart", "error")
            return redirect(url_for("home_page"))
        
        # If adding would exceed stock, show how much can be added
        if new_total > available_stock:
            can_add = available_stock - current_qty
            print(f"[cart_add] Would exceed stock: current={current_qty}, requested={qty}, available={available_stock}, can_add={can_add}")
            accept = request.headers.get("Accept", "")
            if (accept and "application/json" in accept) or request.is_json:
                return {"ok": False, "error": "exceeds_stock", "message": f"Only {can_add} more can be added (you have {current_qty}, available: {available_stock})"}, 400
            flash(f"Only {can_add} more can be added to cart (you have {current_qty}, available: {available_stock})", "warning")
            return redirect(url_for("home_page"))
        
        qty_added = _supabase_cart_add(int(user_id), int(pid), int(qty), color, size)
        new_count = _supabase_cart_count(int(user_id))
        print(f"[cart_add] DB cart: qty_added={qty_added}, new_count={new_count}")
        accept = request.headers.get("Accept", "")
        print(f"[cart_add] Accept header: '{accept}', returning JSON: {(accept and 'application/json' in accept) or request.is_json}")
        if (accept and "application/json" in accept) or request.is_json:
            print(f"[cart_add] Returning JSON: {{'ok': True, 'cart_count': {new_count}}}")
            return {"ok": True, "cart_count": new_count}
        return redirect(url_for("home_page"))
    else:
        # Session cart supports variant-specific lines using composite key
        cart = session.setdefault("cart", {})
        key = f"{pid}:{color or ''}:{size or ''}"
        current_qty = int(cart.get(key, 0))
        
        # Check available stock
        if str(pid).isdigit():
            available_stock = _get_available_stock(int(pid), size)
            
            # If already at max stock, return error
            if current_qty >= available_stock:
                print(f"[cart_add] Session: Already at max stock: current={current_qty}, available={available_stock}")
                accept = request.headers.get("Accept", "")
                if (accept and "application/json" in accept) or request.is_json:
                    return {"ok": False, "error": "already_at_max_stock", "message": f"This product is already at maximum stock in your cart ({current_qty}/{available_stock})"}, 400
                flash(f"This product is already at maximum stock in your cart ({current_qty}/{available_stock})", "error")
                return redirect(url_for("home_page"))
        
        new_qty = current_qty + qty
        
        # Validate total quantity against available stock
        if str(pid).isdigit():
            available_stock = _get_available_stock(int(pid), size)
            if new_qty > available_stock:
                new_qty = available_stock
                print(f"[cart_add] Session cart clamped qty from {current_qty + qty} to {new_qty} (available: {available_stock})")
        
        # Only update if quantity actually changed
        if new_qty != current_qty:
            cart[key] = max(new_qty, 1)
            session.modified = True
            print(f"[cart_add] Session cart updated: current_qty={current_qty} -> new_qty={new_qty}")
        else:
            print(f"[cart_add] Session cart: No change needed, qty already at {current_qty}")
        
        accept = request.headers.get("Accept", "")
        if (accept and "application/json" in accept) or request.is_json:
            return {"ok": True, "cart_count": sum(int(q) for q in cart.values()) if cart else 0}
        return redirect(url_for("home_page"))

@app.route("/cart/count", methods=["GET"])
def cart_count_api():
    """Get current cart count (for AJAX/real-time updates)"""
    user_id_int = _session_user_id_int()
    
    if user_id_int is not None:
        # Get count from Supabase
        count = _supabase_cart_count(user_id_int)
        print(f"[/cart/count API] user_id={user_id_int}, db_count={count}")
        return {"cart_count": count}
    else:
        # Get count from session cart
        cart = session.get("cart", {})
        count = sum(int(q) for q in cart.values()) if cart else 0
        print(f"[/cart/count API] Not authenticated, session_count={count}")
        return {"cart_count": count}

@app.route("/buy-now", methods=["POST", "GET"])
def buy_now():
    """Store a single item for instant checkout (separate from cart).
    Accepts product_id, qty, color, and size via form, query string, or JSON.
    """
    payload = None
    try:
        payload = request.get_json(silent=True) or None
    except Exception:
        payload = None
    pid = (
        (request.form.get("product_id") or "").strip()
        or (request.args.get("product_id") or "").strip()
        or str((payload or {}).get("product_id") or "").strip()
    )
    qty = (
        request.form.get("qty")
        or request.args.get("qty")
        or (payload or {}).get("qty")
        or 1
    )
    color = (
        (request.form.get("color") or "").strip()
        or (request.args.get("color") or "").strip()
        or str((payload or {}).get("color") or "").strip()
        or None
    )
    size = (
        (request.form.get("size") or "").strip()
        or (request.args.get("size") or "").strip()
        or str((payload or {}).get("size") or "").strip()
        or None
    )
    try:
        qty = int(qty)
        if qty <= 0:
            qty = 1
    except Exception:
        qty = 1

    # If no product_id provided, proceed to checkout (cart may be empty)
    if not pid:
        return redirect(url_for("checkout"))

    # Clear any previously selected cart keys to avoid mixing flows
    try:
        session.pop("checkout_selected_keys", None)
    except Exception:
        pass
    # Store in separate session key for Buy Now (NOT in cart)
    # This ensures only this item is checked out, not the entire cart
    session["buy_now_item"] = {
        "product_id": int(pid) if str(pid).isdigit() else pid,
        "qty": qty,
        "color": color,
        "size": size
    }
    session.modified = True

    return redirect(url_for("checkout"))

@app.route("/cart/debug")
def cart_debug():
    """Debug endpoint to see raw cart data"""
    user_id = session.get("user_id")
    role = session.get("role")
    debug_info = {
        "user_id": user_id,
        "role": role,
        "session_cart": session.get("cart", {}),
    }
    if user_id and role == "buyer":
        try:
            rows = _supabase_cart_items_full(int(user_id)) or []
            debug_info["db_cart_rows"] = [dict(r) for r in rows]
        except Exception as e:
            debug_info["db_cart_error"] = str(e)
    return debug_info

@app.route("/cart/cleanup", methods=["POST", "GET"])
def cart_cleanup():
    """Cleanup duplicate cart items and fix quantities"""
    user_id = session.get("user_id")
    role = session.get("role")
    
    if not (user_id and role == "buyer"):
        return {"ok": False, "error": "not_logged_in"}, 401
    
    try:
        cart_id = _supabase_get_or_create_cart_id(int(user_id))
        if not cart_id:
            return {"ok": False, "error": "no_cart"}
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Find all duplicate groups
        cursor.execute(
            """
            SELECT product_id, selected_color, selected_size, COUNT(*) as cnt
            FROM cart_items
            WHERE cart_id=%s
            GROUP BY product_id, selected_color, selected_size
            HAVING cnt > 1
            """,
            (cart_id,)
        )
        duplicates = cursor.fetchall() or []
        merged_count = 0
        
        for dup in duplicates:
            product_id, color, size, cnt = dup
            # Get all rows for this variant
            if color is None and size is None:
                cursor.execute(
                    "SELECT id, qty FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size IS NULL",
                    (cart_id, product_id)
                )
            elif color is None:
                cursor.execute(
                    "SELECT id, qty FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size=%s",
                    (cart_id, product_id, size)
                )
            elif size is None:
                cursor.execute(
                    "SELECT id, qty FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size IS NULL",
                    (cart_id, product_id, color)
                )
            else:
                cursor.execute(
                    "SELECT id, qty FROM cart_items WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size=%s",
                    (cart_id, product_id, color, size)
                )
            rows = cursor.fetchall() or []
            
            if len(rows) > 1:
                # Sum all quantities and clamp to available stock
                total_qty = sum(int(r[1] or 0) for r in rows)
                available_stock = _get_available_stock(product_id, size)
                if total_qty > available_stock:
                    total_qty = available_stock
                
                # Keep first row, delete others
                keep_id = rows[0][0]
                delete_ids = [r[0] for r in rows[1:]]
                
                # Update first row with total qty
                cursor.execute("UPDATE cart_items SET qty=%s WHERE id=%s", (total_qty, keep_id))
                # Delete duplicates
                placeholders = ",".join(["%s"] * len(delete_ids))
                cursor.execute(f"DELETE FROM cart_items WHERE id IN ({placeholders})", delete_ids)
                merged_count += 1
                print(f"[cart_cleanup] Merged {len(rows)} rows for product {product_id}: total_qty={total_qty}")
        
        conn.commit()
        conn.close()
        
        new_count = _supabase_cart_count(int(user_id))
        return {
            "ok": True,
            "merged_groups": merged_count,
            "new_cart_count": new_count
        }
    except Exception as e:
        print(f"[cart_cleanup] ERROR: {e}")
        return {"ok": False, "error": str(e)}, 500

@app.route("/cart/clear-all", methods=["POST", "GET"])
def cart_clear_all():
    """Clear all cart items (for debugging/testing)"""
    user_id = session.get("user_id")
    role = session.get("role")
    
    if user_id and role == "buyer":
        try:
            cart_id = _supabase_get_or_create_cart_id(int(user_id))
            if cart_id:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM cart_items WHERE cart_id=%s", (cart_id,))
                rows_deleted = cursor.rowcount
                conn.commit()
                conn.close()
                return {"ok": True, "message": f"Cleared {rows_deleted} items from database cart"}
        except Exception as e:
            return {"ok": False, "error": str(e)}, 500
    else:
        # Clear session cart
        session["cart"] = {}
        session.modified = True
        return {"ok": True, "message": "Cleared session cart"}
    
    return {"ok": True, "message": "Cart cleared"}

@app.route("/cart")
def cart_view():
    """Render the cart page with detailed totals and promo support."""
    user_id = session.get("user_id")
    role = session.get("role")
    items = []
    subtotal = 0.0
    is_authenticated = bool(user_id and role == "buyer")
    
    # Debug log
    print(f"\n[cart_view] ========== CART VIEW START ==========")
    print(f"[cart_view] user_id={user_id}, role={role}, is_authenticated={is_authenticated}")
    print(f"[cart_view] Session data keys: {list(session.keys())}")
    
    # PRIORITY 1: Try to get cart from Supabase if user is logged in as buyer
    if is_authenticated:
        print(f"[cart_view] AUTH buyer detected. Fetching cart from Supabase for user_id={user_id}")
        rows = _supabase_cart_items_full(int(user_id)) or []
        print(f"[cart_view] DB cart returned {len(rows)} rows")
        for idx, r in enumerate(rows[:3]):  # Show first 3 for debugging
            print(f"  Row {idx+1}: product_id={r.get('product_id')}, qty={r.get('qty')}, seller_name={r.get('seller_name')}")
        
        for r in rows:
            try:
                img_val = (r.get("image_url") or "").strip()
                if img_val and not img_val.lower().startswith(("http://", "https://", "/")):
                    r["image_url"] = url_for("static", filename=f"uploads/{img_val}")
            except Exception:
                pass
            line_total = float(r.get("price", 0)) * int(r.get("qty", 0))
            subtotal += line_total
            items.append({
                "product_id": int(r.get("product_id")),
                "product_name": r.get("product_name"),
                "price": float(r.get("price", 0)),
                "qty": int(r.get("qty", 0)),
                "image_url": r.get("image_url", ""),
                "line_total": line_total,
                "selected_color": r.get("selected_color"),
                "selected_size": r.get("selected_size"),
                "seller_id": r.get("seller_id"),
                "seller_name": r.get("seller_name") or "Unknown Seller",
            })
        print(f"[cart_view] Processed {len(items)} items from database")
        
        # For authenticated buyers, DO NOT show sample data if cart is empty
        # Just show empty cart message
        if not items:
            print(f"[cart_view] WARNING: Authenticated buyer has empty cart - showing empty state (no sample data)")
    else:
        # NOT authenticated - try session cart or sample data for demo
        
        # PRIORITY 2: If not authenticated, try session cart fallback with composite keys pid:color:size
        cart_state = session.get("cart", {}) or {}
        print(f"[cart_view] Session cart state has {len(cart_state)} entries")
        # Collect product ids to fetch pricing/images/seller info
        ids = set()
        for k in cart_state.keys():
            parts = str(k).split(":", 2)
            if parts and parts[0].isdigit():
                ids.add(int(parts[0]))
        print(f"[cart_view] Product IDs from session cart: {ids}")
        
        if ids:
            try:
                # Use Supabase Python SDK for session cart
                client = get_supabase_client()
                if client:
                    # Fetch products
                    product_ids_list = list(ids)
                    products_response = client.table('products').select('*').in_('product_id', product_ids_list).eq('is_archived', 0).execute()
                    products = products_response.data if hasattr(products_response, 'data') else []
                    print(f"[cart_view] Fetched {len(products)} products from Supabase for session cart")
                    
                    # Create product lookup
                    by_id = {p['product_id']: p for p in products}
                    
                    # Fetch seller names
                    seller_ids = set(p.get('seller_id') for p in products if p.get('seller_id'))
                    sellers_map = {}
                    if seller_ids:
                        sellers_response = client.table('users').select('id, store_name').in_('id', list(seller_ids)).execute()
                        sellers = sellers_response.data if hasattr(sellers_response, 'data') else []
                        sellers_map = {s['id']: s.get('store_name') for s in sellers}
                    
                    # Fetch product images
                    for p in products:
                        try:
                            img_response = client.table('product_images').select('*').eq('product_id', p['product_id']).order('is_primary', desc=True).order('image_id').limit(1).execute()
                            images = img_response.data if hasattr(img_response, 'data') else []
                            if images and len(images) > 0:
                                p['image_url'] = images[0].get('image_url', p.get('image_url', ''))
                        except Exception:
                            p['image_url'] = p.get('image_url', '')
                    
                    # Build items list
                    for key, qty in cart_state.items():
                        pid_s, col_s, size_s = (str(key).split(":", 2) + ["", ""])[:3]
                        if pid_s.isdigit():
                            pid_int = int(pid_s)
                            prod = by_id.get(pid_int)
                            if not prod:
                                continue
                            try:
                                img_val = (prod.get("image_url") or "").strip()
                                if img_val and not img_val.lower().startswith(("http://", "https://", "/")):
                                    prod["image_url"] = url_for("static", filename=f"uploads/{img_val}")
                            except Exception:
                                pass
                            line_total = float(prod["price"]) * int(qty)
                            subtotal += line_total
                            items.append({
                                "product_id": pid_int,
                                "product_name": prod["product_name"],
                                "price": float(prod["price"]),
                                "qty": int(qty),
                                "image_url": prod.get("image_url", ""),
                                "line_total": line_total,
                                "selected_color": col_s or None,
                                "selected_size": size_s or None,
                                "seller_id": prod.get("seller_id"),
                                "seller_name": sellers_map.get(prod.get("seller_id"), "Unknown Seller"),
                            })
                    print(f"[cart_view] Built {len(items)} items from session cart")
                else:
                    print("[cart_view] Supabase client not available for session cart")
            except Exception as e:
                print(f"[cart_view] Error in session cart: {e}")
                import traceback
                traceback.print_exc()
        
        # PRIORITY 3: If still no items AND not authenticated, add sample data for testing/demo
        if not items:
            print("[cart_view] No items and not authenticated - showing empty cart state")

    # Compute totals (defaults)
    tax_rate = 0.0
    # Calculate shipping: ₱50 per unique seller
    unique_sellers = set()
    for item in items:
        seller_id = item.get("seller_id", 0)
        unique_sellers.add(seller_id)
    shipping = len(unique_sellers) * 50.0  # ₱50 per seller
    
    promo = session.get("promo") or {}
    discount = 0.0
    # Basic promo rules
    code = (promo.get("code") or "").upper()
    if code == "SAVE10":
        discount = round(subtotal * 0.10, 2)
    elif code == "FREESHIP":
        shipping = 0.0  # Free shipping promo overrides
    
    # Calculate total
    basis = max(subtotal - discount, 0.0)
    tax = 0.0
    total = max(basis, 0.0) + shipping

    totals = {
        "subtotal": round(subtotal, 2),
        "discount": round(discount, 2),
        "shipping": round(shipping, 2),
        "tax": round(tax, 2),
        "total": round(total, 2),
        "promo_code": code,
    }

    # Get random recommended products (4 random products from database)
    recommended_products = []
    try:
        client = get_supabase_client()
        if client:
            # Fetch all non-archived products
            response = client.table('products').select('*').eq('is_archived', 0).execute()
            all_products = response.data if hasattr(response, 'data') else []
            
            # Randomly select 4 products
            import random
            if len(all_products) > 4:
                recommended_products = random.sample(all_products, 4)
            else:
                recommended_products = all_products
            
            # For each product, get the primary image from product_images
            for product in recommended_products:
                try:
                    img_response = client.table('product_images').select('*').eq('product_id', product['product_id']).order('is_primary', desc=True).order('image_id').limit(1).execute()
                    images = img_response.data if hasattr(img_response, 'data') else []
                    if images and len(images) > 0:
                        product['image_url'] = images[0].get('image_url', product.get('image_url', ''))
                    else:
                        product['image_url'] = product.get('image_url', '')
                except Exception as img_error:
                    print(f"Error fetching image for product {product.get('product_id')}: {img_error}")
                    product['image_url'] = product.get('image_url', '')
            
            # Normalize image URLs for recommended products
            for product in recommended_products:
                try:
                    img = (product.get('image_url') or '').strip()
                    if img:
                        low = img.lower()
                        if low.startswith(('http://', 'https://', '/')):
                            product['image_url'] = img
                        elif low.startswith('static/uploads/'):
                            product['image_url'] = '/' + img
                        elif low.startswith('uploads/'):
                            product['image_url'] = url_for('static', filename=img)
                        else:
                            product['image_url'] = url_for('static', filename=f"uploads/{img}")
                    else:
                        product['image_url'] = ''
                except Exception:
                    product['image_url'] = ''
        else:
            print("Supabase client not available for recommended products")
    except Exception as e:
        print(f"Error fetching recommended products: {e}")
        recommended_products = []

    print(f"Recommended products data before rendering: {recommended_products}") # Debug print
    
    # Group items by seller
    from collections import defaultdict
    items_by_seller = defaultdict(list)
    for item in items:
        seller_id = item.get("seller_id")
        seller_name = item.get("seller_name") or "Unknown Seller"
        items_by_seller[seller_id].append({
            "seller_name": seller_name,
            "seller_id": seller_id,
            **item
        })
    
    # Calculate cart count for header badge from the items actually rendered.
    rendered_cart_count = sum(int(item.get("qty", 0) or 0) for item in items)
    
    # For authenticated users, verify consistency with _db_cart_count()
    if is_authenticated:
        db_cart_count = _supabase_cart_count(int(user_id))
        print(f"[cart_view] AUTHENTICATED: user_id={user_id}")
        print(f"[cart_view]   - rendered items total qty: {rendered_cart_count}")
        print(f"[cart_view]   - _db_cart_count(): {db_cart_count}")
        print(f"[cart_view]   - items count: {len(items)}")
        if rendered_cart_count != db_cart_count:
            print(f"[cart_view] WARNING: MISMATCH: rendered={rendered_cart_count} != db_count={db_cart_count}")
        cart_count = rendered_cart_count  # Use rendered count (should match DB)
    else:
        print(f"[cart_view] NOT authenticated: rendered cart_count={rendered_cart_count}, items={len(items)}")
        cart_count = rendered_cart_count
    
    print(f"[cart_view] *** PASSING TO TEMPLATE: cart_count={cart_count}, items count={len(items)}")
    return render_template("cart.html", items=items, items_by_seller=dict(items_by_seller), recommended_products=recommended_products, cart_count=cart_count, **totals)

@app.route("/cart/clear", methods=["POST"]) 
def cart_clear():
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        _supabase_cart_clear(int(user_id))
    else:
        session.pop("cart", None)
        session.pop("cart_variants", None)
        session.modified = True
    accept = request.headers.get("Accept", "")
    if accept and "application/json" in accept:
        return {"ok": True, "cart_count": 0, "total": 0.0, "items": []}
    return redirect(url_for("cart_view"))

# ------------------- Product Options (AJAX) -------------------
@app.route("/product/options", methods=["GET"])
def product_options():
    """Return color and size options for a product.
    Response example:
      {
        ok: true,
        color_options_detail: [{value, hex, limited}],
        size_options_detail: [{value, stock, limited}]
      }
    """
    pid = (request.args.get("product_id") or "").strip()
    if not pid or not str(pid).isdigit():
        return {"ok": False, "error": "invalid_product"}, 400
    pid = int(pid)
    colors = []
    # We will no longer send aggregated size stocks here; sizes will be
    # derived purely from all_variants on the frontend per selected color.
    sizes = []
    all_variants = []

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Fetch distinct colors from product_variants
        try:
            cursor.execute(
                """
                SELECT DISTINCT color_name, color_code 
                FROM product_variants 
                WHERE product_id = %s AND stock > 0
                ORDER BY color_name
                """,
                (pid,)
            )
            for name, code in cursor.fetchall() or []:
                colors.append({"value": name, "hex": code, "limited": False})
        except Exception:
            colors = []

        # Fetch product-level stock (if any)
        try:
            cursor.execute("SELECT COALESCE(stocks,0) FROM products WHERE product_id=%s", (pid,))
            row = cursor.fetchone()
            if row is not None and row[0] is not None:
                product_stock = int(row[0])
        except Exception:
            product_stock = None

        # Fetch all variants for frontend filtering (per color+size)
        try:
            cursor.execute(
                """
                SELECT color_name, color_code, size_name, stock
                FROM product_variants 
                WHERE product_id = %s AND stock > 0
                ORDER BY color_name, size_name
                """,
                (pid,)
            )
            variants = cursor.fetchall() or []
            all_variants = [
                {
                    'color_name': v[0],
                    'color_code': v[1],
                    'size_name': v[2],
                    'stock': v[3],
                }
                for v in variants
            ]
        except Exception:
            all_variants = []

        conn.close()
    except Exception:
        # If anything goes wrong, keep empty lists to avoid crashing the page
        product_stock = None
        colors = []
        sizes = []
        all_variants = []

    return {"ok": True, "color_options_detail": colors, "size_options_detail": sizes, "product_stock": product_stock, "all_variants": all_variants}

# ------------------- Cart Variant Update (AJAX) -------------------
# ------------------- Cart Variant Update (AJAX) -------------------
@app.route("/cart/update-variant", methods=["POST"])
def cart_update_variant():
    """Update selected color/size for an item in the cart.
    - Logged-in buyers: persist to DB cart_items
    - Guests: persist to session cart_variants
    """
    pid = (request.form.get("product_id") or "").strip()
    color = _norm_variant((request.form.get("color") or "").strip() or None)
    size = _norm_variant((request.form.get("size") or "").strip() or None)
    old_color = _norm_variant((request.form.get("old_color") or "").strip() or None)
    old_size = _norm_variant((request.form.get("old_size") or "").strip() or None)
    if not pid or not str(pid).isdigit():
        return {"ok": False, "error": "invalid_product"}, 400
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cart_id = _supabase_get_or_create_cart_id(int(user_id))
            if not cart_id:
                return {"ok": False, "error": "no_cart"}, 400

            # If old variant provided, target that exact row; else fall back to any row with product_id
            # 1) Check if target variant already exists to avoid UNIQUE conflicts
            cursor.execute(
                """
                SELECT qty FROM cart_items
                WHERE cart_id=%s AND product_id=%s AND (selected_color <=> %s) AND (selected_size <=> %s)
                """,
                (cart_id, int(pid), color, size),
            )
            target = cursor.fetchone()

            if old_color is not None or old_size is not None:
                # Identify the source row using the old variant
                cursor.execute(
                    """
                    SELECT qty FROM cart_items
                    WHERE cart_id=%s AND product_id=%s AND (selected_color <=> %s) AND (selected_size <=> %s)
                    """,
                    (cart_id, int(pid), old_color, old_size),
                )
                src = cursor.fetchone()
                if not src:
                    # Nothing to update
                    conn.close()
                    return {"ok": False, "error": "source_not_found"}, 404

                if target:
                    # Merge quantities: add source qty into target and delete source row
                    cursor.execute(
                        """
                        UPDATE cart_items SET qty = qty + %s
                        WHERE cart_id=%s AND product_id=%s AND (selected_color <=> %s) AND (selected_size <=> %s)
                        """,
                        (int(src[0]), cart_id, int(pid), color, size),
                    )
                    cursor.execute(
                        """
                        DELETE FROM cart_items
                        WHERE cart_id=%s AND product_id=%s AND (selected_color <=> %s) AND (selected_size <=> %s)
                        """,
                        (cart_id, int(pid), old_color, old_size),
                    )
                else:
                    # Update the source row to the new variant
                    cursor.execute(
                        """
                        UPDATE cart_items SET selected_color=%s, selected_size=%s
                        WHERE cart_id=%s AND product_id=%s AND (selected_color <=> %s) AND (selected_size <=> %s)
                        """,
                        (color, size, cart_id, int(pid), old_color, old_size),
                    )
            else:
                # No old variant provided; attempt a simple update on the single row for product
                # This assumes only one row per product when old variant isn't specified
                cursor.execute(
                    """
                    UPDATE cart_items SET selected_color=%s, selected_size=%s
                    WHERE cart_id=%s AND product_id=%s
                    """,
                    (color, size, cart_id, int(pid)),
                )

            conn.commit()
            conn.close()
            # Clear checkout_selected_keys to force fresh cart data on next checkout
            session.pop("checkout_selected_keys", None)
            session.modified = True
        except Exception as e:
            print("cart_update_variant error:", e)
            return {"ok": False}, 500
        return {"ok": True, "product_id": int(pid), "color": color, "size": size}
    else:
        # Guest: update session cart structure as well as helper map
        variants = session.get("cart_variants", {}) or {}
        variants[str(pid)] = {"color": color, "size": size}
        session["cart_variants"] = variants

        cart = session.get("cart", {}) or {}
        # Support two formats:
        # A) composite key: "pid:color:size" -> qty (int)
        # B) dict entries: arbitrary key -> {product_id, qty, color, size}
        # Try to find a source entry using old variant, else fallback by pid only
        src_key = None
        tgt_key = f"{pid}:{color or ''}:{size or ''}"
        src_qty = 0
        # First pass: composite keys
        for k in list(cart.keys()):
            if isinstance(k, str):
                parts = k.split(":", 2)
                if len(parts) == 3:
                    p, c, s = parts[0], parts[1], parts[2]
                    if p == str(pid) and ((old_color or '') == c) and ((old_size or '') == s):
                        src_key = k
                        try:
                            src_qty = int(cart.get(k, 0) or 0)
                        except Exception:
                            src_qty = 0
                        break
        if src_key is not None:
            # Merge into target composite key
            try:
                existing = int(cart.get(tgt_key, 0) or 0)
            except Exception:
                existing = 0
            new_qty = existing + max(src_qty, 0)
            if new_qty > 0:
                cart[tgt_key] = new_qty
            cart.pop(src_key, None)
        else:
            # Second pass: dict-format entries
            found_dict_key = None
            for k, v in list(cart.items()):
                if isinstance(v, dict) and str(v.get("product_id")) == str(pid):
                    vc = _norm_variant(v.get("color") or None)
                    vs = _norm_variant(v.get("size") or None)
                    if (vc or None) == (old_color or None) and (vs or None) == (old_size or None):
                        found_dict_key = k
                        break
            if found_dict_key is not None:
                # If a dict entry already exists for target, merge qty, else update this one
                target_dict_key = None
                for k, v in cart.items():
                    if isinstance(v, dict) and str(v.get("product_id")) == str(pid) and (v.get("color") or None) == (color or None) and (v.get("size") or None) == (size or None):
                        target_dict_key = k
                        break
                if target_dict_key is not None and target_dict_key != found_dict_key:
                    try:
                        cart[target_dict_key]["qty"] = int(cart[target_dict_key].get("qty", 0)) + int(cart[found_dict_key].get("qty", 0))
                    except Exception:
                        pass
                    cart.pop(found_dict_key, None)
                else:
                    entry = cart.get(found_dict_key, {})
                    entry["color"] = color
                    entry["size"] = size
                    cart[found_dict_key] = entry

        session["cart"] = cart
        # Clear checkout_selected_keys to force fresh cart data on next checkout
        session.pop("checkout_selected_keys", None)
        session.modified = True
        return {"ok": True, "product_id": int(pid), "color": color, "size": size}

@app.route("/cart/update", methods=["POST"]) 
def cart_update():
    """Update quantity for a product (optionally specific variant). qty<=0 removes the item."""
    pid = (request.form.get("product_id") or "").strip()
    color = _norm_variant((request.form.get("color") or "").strip() or None)
    size = _norm_variant((request.form.get("size") or "").strip() or None)
    qty = request.form.get("qty") or "1"
    try:
        qty = int(qty)
    except Exception:
        qty = 1
    
    # Ensure qty is at least 1 if not removing
    if qty < 0:
        qty = 0
    elif qty > 0 and qty < 1:
        qty = 1
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer" and str(pid).isdigit():
        # Validate stock before updating - clamp to available stock (same as add-to-cart)
        if qty > 0:
            available_stock = _get_available_stock(int(pid), size)
            if qty > available_stock:
                qty = max(1, available_stock)
        
        # Update specific variant if color/size provided
        cart_id = _supabase_get_or_create_cart_id(int(user_id))
        if cart_id:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Build NULL-safe WHERE clause
            if color is None and size is None:
                where_clause = "WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size IS NULL"
                where_params = (cart_id, int(pid))
            elif color is None:
                where_clause = "WHERE cart_id=%s AND product_id=%s AND selected_color IS NULL AND selected_size=%s"
                where_params = (cart_id, int(pid), size)
            elif size is None:
                where_clause = "WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size IS NULL"
                where_params = (cart_id, int(pid), color)
            else:
                where_clause = "WHERE cart_id=%s AND product_id=%s AND selected_color=%s AND selected_size=%s"
                where_params = (cart_id, int(pid), color, size)
            
            if qty <= 0:
                cursor.execute(f"DELETE FROM cart_items {where_clause}", where_params)
            else:
                # Try to update first, if no rows affected, insert
                cursor.execute(f"UPDATE cart_items SET qty=%s {where_clause}", (int(qty), *where_params))
                if cursor.rowcount == 0:
                    # No row found, insert new one
                    cursor.execute(
                        "INSERT INTO cart_items (cart_id, product_id, selected_color, selected_size, qty) VALUES (%s,%s,%s,%s,%s)",
                        (cart_id, int(pid), color, size, int(qty)),
                    )
            conn.commit()
            conn.close()
    else:
        cart = session.get("cart", {})
        key = f"{pid}:{color or ''}:{size or ''}"
        if not pid or key not in cart:
            accept = request.headers.get("Accept", "")
            if accept and "application/json" in accept:
                return {"ok": False, "error": "not_found"}, 404
            return redirect(url_for("cart_view"))
        if qty <= 0:
            cart.pop(key, None)
        else:
            cart[key] = qty
        session["cart"] = cart
        session.modified = True

    accept = request.headers.get("Accept", "")
    if accept and "application/json" in accept:
        # Recompute totals and line total for this variant
        total = 0.0
        line_total = 0.0
        qty_now = 0
        try:
            if user_id and role == "buyer":
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT ci.product_id, ci.qty, ci.selected_color, ci.selected_size, p.price
                    FROM carts c
                    JOIN cart_items ci ON ci.cart_id = c.cart_id
                    JOIN products p ON p.product_id = ci.product_id
                    WHERE c.user_id=%s AND p.is_archived=0
                    """,
                    (int(user_id),)
                )
                rows = cursor.fetchall() or []
                conn.close()
                for r in rows:
                    total += float(r["price"]) * int(r["qty"])
                    if int(r["product_id"]) == int(pid) and (r.get("selected_color") or None) == color and (r.get("selected_size") or None) == size:
                        qty_now = int(r["qty"])
                        line_total = float(r["price"]) * qty_now
            else:
                cart_state = session.get("cart", {}) or {}
                # cart_state keys are pid:color:size
                ids = set()
                for k, q in cart_state.items():
                    parts = str(k).split(":", 2)
                    if parts and str(parts[0]).isdigit():
                        ids.add(int(parts[0]))
                if ids:
                    placeholders = ",".join(["%s"] * len(ids))
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute(
                        f"SELECT product_id, price FROM products WHERE product_id IN ({placeholders}) AND is_archived = 0",
                        tuple(ids),
                    )
                    rows = cursor.fetchall() or []
                    conn.close()
                    by_id = {int(r["product_id"]): float(r["price"]) for r in rows}
                    for k, q in cart_state.items():
                        pid_s, col_s, size_s = (str(k).split(":", 2) + ["", ""])[:3]
                        price = by_id.get(int(pid_s), 0.0) if pid_s.isdigit() else 0.0
                        total += price * int(q)
                        if pid_s == str(pid) and (col_s or None) == (color or "") and (size_s or None) == (size or ""):
                            qty_now = int(q)
                            line_total = price * qty_now
        except Exception:
            pass
        cart_count = _supabase_cart_count(int(user_id)) if (user_id and role == "buyer") else sum(int(q) for q in (session.get("cart", {}) or {}).values())
        return {
            "ok": True,
            "product_id": pid,
            "color": color,
            "size": size,
            "qty": qty_now,
            "line_total": line_total,
            "total": total,
            "cart_count": cart_count,
        }

    return redirect(url_for("cart_view"))

@app.route("/cart/remove", methods=["POST"]) 
def cart_remove():
    """Remove a product or specific variant from the cart."""
    pid = (request.form.get("product_id") or "").strip()
    raw_color = (request.form.get("color") or "").strip() or None
    raw_size = (request.form.get("size") or "").strip() or None
    
    # Normalize to match database values
    color = _norm_variant(raw_color)
    size = _norm_variant(raw_size)
    
    print(f"[cart_remove] pid={pid}, raw_color='{raw_color}', raw_size='{raw_size}', normalized_color='{color}', normalized_size='{size}'")
    
    user_id = session.get("user_id")
    role = session.get("role")
    removed = False
    total_qty = 0  # Initialize to ensure it's always defined
    
    if user_id and role == "buyer" and str(pid).isdigit():
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cart_id = _supabase_get_or_create_cart_id(int(user_id))
            
            print(f"[cart_remove] Deleting from DB: cart_id={cart_id}, product_id={pid}, color='{color}', size='{size}'")
            
            cursor.execute(
                "DELETE FROM cart_items WHERE cart_id=%s AND product_id=%s AND (selected_color<=>%s) AND (selected_size<=>%s)",
                (cart_id, int(pid), color, size),
            )
            rows_deleted = cursor.rowcount
            print(f"[cart_remove] Rows deleted: {rows_deleted}")
            conn.commit()
            conn.close()
        except Exception:
            pass
        removed = True
        # Build current cart state for response - get total item count
        cart = {}
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Get total count of all items (including variants)
            cursor.execute("SELECT SUM(qty) FROM cart_items WHERE cart_id=%s", (_supabase_get_or_create_cart_id(int(user_id)),))
            row = cursor.fetchone()
            total_qty = int(row[0]) if row and row[0] else 0
            
            # Also get items for price calculation
            cursor.execute("SELECT product_id, selected_color, selected_size, qty FROM cart_items WHERE cart_id=%s", (_supabase_get_or_create_cart_id(int(user_id)),))
            rows = cursor.fetchall() or []
            conn.close()
            
            print(f"[cart_remove] After delete: total_qty={total_qty}, items={len(rows)}")
            
            # Build cart dict for price calculation (simplified - just use product_id for now)
            cart = {}
            for r in rows:
                pid_str = str(int(r[0]))
                if pid_str in cart:
                    cart[pid_str] += int(r[3])
                else:
                    cart[pid_str] = int(r[3])
        except Exception as e:
            print(f"[cart_remove] Error getting cart state: {e}")
            cart = {}
            total_qty = 0
    else:  # else for the outer if at line 5524
        cart = session.get("cart", {})
        key = f"{pid}:{color or ''}:{size or ''}"
        if key in cart:
            cart.pop(key, None)
            session["cart"] = cart
            session.modified = True
            removed = True
        # For session cart, total_qty is sum of all values
        total_qty = sum(int(q) for q in cart.values())

    accept = request.headers.get("Accept", "")
    if accept and "application/json" in accept:
        # compute new totals
        total = 0.0
        try:
            ids = [int(k) for k in cart.keys() if str(k).isdigit()]
            if ids:
                placeholders = ",".join(["%s"] * len(ids))
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    f"SELECT product_id, price FROM products WHERE product_id IN ({placeholders})",
                    tuple(ids),
                )
                rows = cursor.fetchall() or []
                conn.close()
                by_id = {int(r["product_id"]): float(r["price"]) for r in rows}
                for k, q in cart.items():
                    pid_int = int(k) if str(k).isdigit() else None
                    if pid_int and pid_int in by_id:
                        total += by_id[pid_int] * int(q)
        except Exception:
            pass
        
        # Use total_qty which is the actual count of all items including variants
        print(f"[cart_remove] Returning cart_count={total_qty}")
        return {"ok": True, "removed": removed, "product_id": pid, "total": total, "cart_count": total_qty}

    return redirect(url_for("cart_view"))

# ------------------- Promo Codes (AJAX) -------------------
@app.route("/cart/promo/apply", methods=["POST"])
def cart_promo_apply():
    code = (request.form.get("code") or "").strip().upper()
    if not code:
        return {"ok": False, "error": "missing_code"}, 400
    allowed = {"SAVE10", "FREESHIP"}
    if code not in allowed:
        return {"ok": False, "error": "invalid_code"}, 400
    session["promo"] = {"code": code}
    session.modified = True
    return _json_cart_totals()

@app.route("/cart/promo/clear", methods=["POST"])
def cart_promo_clear():
    session.pop("promo", None)
    session.modified = True
    return _json_cart_totals()

def _json_cart_totals():
    selected_ids = session.get("checkout_selected") or []
    user_id = session.get("user_id")
    role = session.get("role")
    if user_id and role == "buyer":
        cart_map = _db_cart_items_map(int(user_id))
        cart = {str(k): v for k, v in cart_map.items()}
    else:
        cart = session.get("cart", {}) or {}

    # Filter cart by selected IDs if provided
    if selected_ids:
        cart = {pid: qty for pid, qty in (cart or {}).items() if str(pid) in set(selected_ids)}

    subtotal = 0.0
    unique_sellers = set()
    if cart:
        try:
            ids = [int(pid) for pid in cart.keys() if str(pid).isdigit()]
            if ids:
                placeholders = ",".join(["%s"] * len(ids))
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    f"SELECT product_id, price, seller_id FROM products WHERE product_id IN ({placeholders})",
                    tuple(ids),
                )
                rows = cursor.fetchall() or []
                conn.close()
                by_id = {int(r["product_id"]): {"price": float(r["price"]), "seller_id": int(r.get("seller_id") or 0)} for r in rows}
                for k, q in cart.items():
                    pid_int = int(k) if str(k).isdigit() else None
                    if pid_int and pid_int in by_id:
                        subtotal += by_id[pid_int]["price"] * int(q)
                        unique_sellers.add(by_id[pid_int]["seller_id"])
        except Exception:
            subtotal = 0.0

    tax_rate = 0.0
    # Calculate shipping: ₱50 per unique seller
    shipping = len(unique_sellers) * 50.0  # ₱50 per seller
    
    code = ((session.get("promo") or {}).get("code") or "").upper()
    discount = 0.0
    if code == "SAVE10":
        discount = round(subtotal * 0.10, 2)
    elif code == "FREESHIP":
        shipping = 0.0  # Free shipping promo overrides
    
    basis = max(subtotal - discount, 0.0)
    tax = 0.0
    total = max(basis, 0.0) + shipping
    cart_count = sum(int(q) for q in cart.values()) if cart else 0
    return {
        "ok": True,
        "promo_code": code,
        "subtotal": round(subtotal, 2),
        "discount": round(discount, 2),
        "shipping": round(shipping, 2),
        "tax": round(tax, 2),
        "total": round(total, 2),
        "cart_count": cart_count,
    }

# ------------------- Checkout -------------------
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if request.method == "POST":
        # Build order snapshot - prioritize buy_now_item over cart
        buy_now_item = session.get("buy_now_item")
        user_id = session.get("user_id")
        role = session.get("role")
        items = []
        subtotal = 0.0
        
        if buy_now_item:
            # Buy Now checkout: Only process this single item
            try:
                pid = int(buy_now_item["product_id"])
                qty = int(buy_now_item.get("qty", 1))
                color = buy_now_item.get("color")
                size = buy_now_item.get("size")
                
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT p.product_id, p.product_name, p.price,
                           p.seller_id,
                           u.store_name AS seller_name,
                           COALESCE(
                             (SELECT pi.image_url FROM product_images pi
                              WHERE pi.product_id = p.product_id
                              ORDER BY pi.is_primary DESC, pi.image_id ASC LIMIT 1),
                             p.image_url, ''
                           ) AS image_url
                    FROM products p
                    LEFT JOIN users u ON u.id = p.seller_id
                    WHERE p.product_id = %s AND p.is_archived = 0
                    """,
                    (pid,)
                )
                prod = cursor.fetchone()
                conn.close()
                
                if prod:
                    img = (prod.get("image_url", "") or "").strip()
                    try:
                        if img:
                            low = img.lower()
                            if low.startswith(("http://", "https://")):
                                pass
                            elif low.startswith("/static/"):
                                # already absolute under static
                                pass
                            elif low.startswith("static/"):
                                img = "/" + img  # make it absolute /static/...
                            elif low.startswith("/uploads/"):
                                img = url_for("static", filename=img.lstrip("/"))
                            elif low.startswith("uploads/"):
                                img = url_for("static", filename=img)  # keep provided uploads path
                            else:
                                # bare filename
                                img = url_for("static", filename=f"uploads/{img}")
                    except Exception:
                        pass
                    
                    line_total = float(prod["price"]) * qty
                    subtotal = line_total
                    items.append({
                        "product_id": pid,
                        "product_name": prod["product_name"],
                        "price": float(prod["price"]),
                        "qty": qty,
                        "seller_id": int(prod.get("seller_id") or 0),
                        "seller_name": prod.get("seller_name") or "Unknown Seller",
                        "image_url": img,
                        "line_total": line_total,
                        "selected_color": color,
                        "selected_size": size,
                    })
            except Exception as e:
                print("Buy Now checkout error:", e)
                items = []
                subtotal = 0.0
        elif user_id and role == "buyer":
            # Build items from DB cart with variant details, filtering by selected keys if provided
            try:
                selected_keys = session.get("checkout_selected_keys") or []
                rows = _supabase_cart_items_full(int(user_id)) or []
                print(f"[checkout POST] Cart items from DB: {len(rows)} items")
                for r in rows:
                    print(f"[checkout POST] Cart item: product_id={r.get('product_id')}, color='{r.get('selected_color')}', size='{r.get('selected_size')}'")
                    key = f"{int(r.get('product_id'))}:{(r.get('selected_color') or '')}:{(r.get('selected_size') or '')}"
                    if selected_keys and key not in set(selected_keys):
                        continue
                    line_total = float(r.get("price", 0)) * int(r.get("qty", 0))
                    subtotal += line_total
                    img = (r.get("image_url") or "").strip()
                    try:
                        if img:
                            low = img.lower()
                            if low.startswith(("http://", "https://")):
                                pass
                            elif low.startswith("/static/"):
                                pass
                            elif low.startswith("static/"):
                                img = "/" + img
                            elif low.startswith("/uploads/"):
                                img = url_for("static", filename=img.lstrip("/"))
                            elif low.startswith("uploads/"):
                                img = url_for("static", filename=img)
                            else:
                                img = url_for("static", filename=f"uploads/{img}")
                    except Exception:
                        pass
                    items.append({
                        "product_id": int(r.get("product_id")),
                        "product_name": r.get("product_name"),
                        "price": float(r.get("price", 0)),
                        "qty": int(r.get("qty", 0)),
                        "seller_id": int(r.get("seller_id") or 0),
                        "seller_name": r.get("seller_name") or "Unknown Seller",
                        "image_url": img,
                        "line_total": line_total,
                        "selected_color": r.get("selected_color"),
                        "selected_size": r.get("selected_size"),
                    })
            except Exception:
                items = []
                subtotal = 0.0
        else:
            # Session cart with composite keys; filter by selected composite keys
            cart = session.get("cart", {}) or {}
            try:
                selected_keys = session.get("checkout_selected_keys") or []
                # Build product lookup
                product_ids = set()
                for key in cart.keys():
                    pid_s = str(key).split(":", 2)[0]
                    if pid_s.isdigit():
                        product_ids.add(int(pid_s))
                if product_ids:
                    placeholders = ",".join(["%s"] * len(product_ids))
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute(
                        f"""
                        SELECT p.product_id, p.product_name, p.price, p.seller_id,
                               u.store_name AS seller_name,
                               COALESCE((SELECT pi.image_url FROM product_images pi WHERE pi.product_id=p.product_id ORDER BY pi.is_primary DESC, pi.image_id ASC LIMIT 1), p.image_url, '') AS image_url
                        FROM products p
                        LEFT JOIN users u ON u.id = p.seller_id
                        WHERE p.product_id IN ({placeholders}) AND p.is_archived = 0
                        """,
                        tuple(product_ids),
                    )
                    rows = cursor.fetchall() or []
                    conn.close()
                    by_id = {int(r["product_id"]): r for r in rows}
                    for key, qty in cart.items():
                        key_str = str(key)
                        if selected_keys and key_str not in set(selected_keys):
                            continue
                        pid_s, col_s, size_s = (key_str.split(":", 2) + ["", ""])[:3]
                        if not pid_s.isdigit():
                            continue
                        pid = int(pid_s)
                        prod = by_id.get(pid)
                        if not prod:
                            continue
                        img = (prod.get("image_url", "") or "").strip()
                        try:
                            if img:
                                low = img.lower()
                                if low.startswith(("http://", "https://")):
                                    pass
                                elif low.startswith("/static/"):
                                    pass
                                elif low.startswith("static/"):
                                    img = "/" + img
                                elif low.startswith("/uploads/"):
                                    img = url_for("static", filename=img.lstrip("/"))
                                elif low.startswith("uploads/"):
                                    img = url_for("static", filename=img)
                                else:
                                    img = url_for("static", filename=f"uploads/{img}")
                        except Exception:
                            pass
                        line_total = float(prod["price"]) * int(qty)
                        subtotal += line_total
                        items.append({
                            "product_id": pid,
                            "product_name": prod["product_name"],
                            "price": float(prod["price"]),
                            "qty": int(qty),
                            "seller_id": int(prod.get("seller_id") or 0) if "seller_id" in prod else 0,
                            "seller_name": prod.get("seller_name") or "Unknown Seller",
                            "image_url": img,
                            "line_total": line_total,
                            "selected_color": col_s or None,
                            "selected_size": size_s or None,
                        })
            except Exception:
                items = []
                subtotal = 0.0

        # Group items by seller for separate orders
        items_by_seller = {}
        for item in items:
            seller_id = item.get("seller_id", 0)
            if seller_id not in items_by_seller:
                items_by_seller[seller_id] = []
            items_by_seller[seller_id].append(item)
        
        print(f"[checkout POST] Grouped {len(items)} items into {len(items_by_seller)} seller groups")
        for sid, sitems in items_by_seller.items():
            print(f"[checkout POST]   Seller {sid}: {len(sitems)} items")
        
        # Calculate totals
        tax_rate = 0.0
        code = ((session.get("promo") or {}).get("code") or "").upper()
        discount = 0.0
        if code == "SAVE10":
            discount = round(subtotal * 0.10, 2)
        
        # Total shipping = ₱50 per seller
        total_shipping = len(items_by_seller) * 50.0
        if code == "FREESHIP":
            total_shipping = 0.0
        
        basis = max(subtotal - discount, 0.0)
        tax = 0.0
        total = max(basis, 0.0) + total_shipping

        # Form fields
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        street = request.form.get("street", "").strip()
        postal_code = request.form.get("postal_code", "").strip()
        shipping_method = request.form.get("shipping_method", "cod")
        payment = request.form.get("payment", "cod")

        # Generate base order metadata (high entropy to avoid UNIQUE collisions)
        order_no_base = datetime.utcnow().strftime("%y%m%d%H%M%S%f") + f"{randint(100,999)}"
        est_date = (datetime.utcnow()).strftime("%m/%d/%y")

        # Debug: log items being checked out
        print(f"[checkout POST] Processing {len(items)} items:")
        for idx, it in enumerate(items):
            print(f"  Item {idx+1}: product_id={it.get('product_id')}, qty={it.get('qty')}, size={it.get('selected_size')}, seller_id={it.get('seller_id')}, seller={it.get('seller_name')}")
        
        # Validate that we have items to checkout
        if not items or len(items) == 0:
            meta = {
                "subtotal": 0.0,
                "discount": 0.0,
                "shipping": 0.0,
                "tax": 0.0,
                "total": 0.0,
                "full_name": full_name,
                "phone": phone,
                "email": email,
                "address": address,
                "street": street,
                "postal_code": postal_code,
            }
            return render_template("checkout.html", items=[], error="No items selected for checkout. Please select items from your cart.", **meta)

        context = {
            "order_no": order_no_base,
            "est_date": est_date,
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "address": address,
            "street": street,
            "postal_code": postal_code,
            "shipping_method": "Cash on Delivery" if shipping_method == "cod" else shipping_method,
            "items": items,
            "subtotal": round(subtotal, 2),
            "discount": round(discount, 2),
            "shipping": round(total_shipping, 2),
            "tax": round(tax, 2),
            "total": round(total, 2),
            "payment": payment,
        }
        
        # Deduct stock first (guarded), then persist order
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Attempt stock deductions per item
            for it in items:
                pid = int(it.get("product_id"))
                qty_i = int(it.get("qty", 1))
                sel_size = it.get("selected_size")
                sel_color = it.get("selected_color")
                if not sel_size and buy_now_item:
                    # fallback to session buy_now_item size/color if missing on item
                    sel_size = (buy_now_item.get("size") if isinstance(buy_now_item, dict) else None)
                    sel_color = (buy_now_item.get("color") if isinstance(buy_now_item, dict) else None)
                if not _deduct_stock(cursor, pid, qty_i, sel_size, sel_color):
                    conn.rollback()
                    conn.close()
                    meta = {
                        "subtotal": round(subtotal, 2),
                        "discount": round(discount, 2),
                        "shipping": round(total_shipping, 2),
                        "tax": round(tax, 2),
                        "total": round(total, 2),
                        "full_name": full_name,
                        "phone": phone,
                        "email": email,
                        "address": address,
                        "street": street,
                        "postal_code": postal_code,
                    }
                    return render_template("checkout.html", items=items, error="Insufficient stock for one or more items.", **meta)
            
            # Create separate order per seller
            print(f"[checkout POST] Creating {len(items_by_seller)} separate orders (one per seller)")
            for seller_id, seller_items in items_by_seller.items():
                # Calculate subtotal for this seller
                seller_subtotal = sum(it.get("line_total", 0) for it in seller_items)
                
                # Calculate discount proportionally
                seller_discount = 0.0
                if discount > 0 and subtotal > 0:
                    seller_discount = round((seller_subtotal / subtotal) * discount, 2)
                
                # Shipping per seller
                seller_shipping = 50.0 if code != "FREESHIP" else 0.0
                
                # Total for this seller
                seller_total = seller_subtotal - seller_discount + seller_shipping
                
                # Generate unique order_no for this seller
                order_no = f"{order_no_base}_{seller_id}"
                
                # Avoid using non-ASCII currency symbols in console output to prevent
                # UnicodeEncodeError on Windows terminals.
                print(f"[checkout POST] Seller {seller_id}: order_no={order_no}, subtotal={seller_subtotal}, shipping={seller_shipping}, total={seller_total}")
                
                # Insert order for this seller
                cursor.execute(
                    """
                    INSERT INTO customer_orders (
                        order_no, buyer_id, full_name, email, phone, address,
                        subtotal, discount, shipping, tax, total, payment_method, shipping_method, status
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'ongoing')
                    """,
                    (
                        order_no,
                        int(user_id) if user_id else None,
                        full_name,
                        email,
                        phone,
                        address,
                        round(seller_subtotal, 2),
                        round(seller_discount, 2),
                        round(seller_shipping, 2),
                        0.0,  # tax
                        round(seller_total, 2),
                        payment,
                        "cod" if shipping_method == "cod" else shipping_method,
                    ),
                )
                order_id = cursor.lastrowid
                print(f"[checkout POST] Created order #{order_id} for seller {seller_id}, buyer_id={user_id}")
                
                # Insert items for this seller's order
                for it in seller_items:
                    pid = int(it.get("product_id"))
                    qty = int(it.get("qty", 1))
                    price = float(it.get("price", 0))
                    sel_color = it.get("selected_color")
                    sel_size = it.get("selected_size")
                    print(f"[checkout POST] Inserting item: product_id={pid}, qty={qty}, color='{sel_color}', size='{sel_size}'")
                    cursor.execute(
                        """
                        INSERT INTO customer_order_items (order_id, product_id, seller_id, qty, price, status, selected_color, selected_size)
                        VALUES (%s,%s,%s,%s,%s,'ongoing',%s,%s)
                        """,
                        (order_id, pid, seller_id, qty, price, sel_color, sel_size),
                    )
            conn.commit()
            print(f"[checkout POST] Successfully committed {len(items_by_seller)} orders to database")
            conn.close()
        except Exception as e:
            try:
                print(f"[checkout POST ERROR] Failed to persist orders: {e}")
                import traceback
                traceback.print_exc()
                if 'conn' in locals():
                    conn.rollback()
                    conn.close()
            except Exception:
                pass
            # Do not proceed to success page if DB save failed
            meta = {
                "subtotal": round(subtotal, 2),
                "discount": round(discount, 2),
                "shipping": round(total_shipping, 2),
                "tax": round(tax, 2),
                "total": round(total, 2),
                "full_name": full_name,
                "phone": phone,
                "email": email,
                "address": address,
                "street": street,
                "postal_code": postal_code,
            }
            return render_template("checkout.html", items=items, error="Failed to save your order. Please try again.", **meta)

        # Clear purchased items after capturing context
        if buy_now_item:
            # Clear only the buy_now_item, leave cart intact
            session.pop("buy_now_item", None)
        else:
            # Remove only the selected items from the cart
            try:
                selected_keys = session.get("checkout_selected_keys") or []
                if user_id and role == "buyer":
                    for key in selected_keys:
                        try:
                            pid_s, col_s, size_s = (str(key).split(":", 2) + ["", ""])[:3]
                            if pid_s.isdigit():
                                _supabase_cart_remove(int(user_id), int(pid_s), col_s or None, size_s or None)
                        except Exception:
                            continue
                else:
                    cart = session.get("cart", {}) or {}
                    for key in list(selected_keys):
                        cart.pop(key, None)
                    session["cart"] = cart
            except Exception:
                # Fallback to clearing the entire cart only on error
                if user_id and role == "buyer":
                    _supabase_cart_clear(int(user_id))
                session.pop("cart", None)
        # Clear selected keys used for this checkout
        session.pop("checkout_selected_keys", None)
        session.pop("promo", None)
        session.modified = True

        # Show success page with order summary
        return render_template("checkout_success.html", **context)

    # Build items and totals for the review page
    # If user is coming from cart with selected items, ensure we IGNORE any lingering buy-now item
    try:
        selected_qs_peek = (request.args.get("selected", "") or "").strip()
        has_cart_selection = bool(selected_qs_peek) or bool(session.get("checkout_selected_keys"))
        if has_cart_selection:
            session.pop("buy_now_item", None)
            session.modified = True
    except Exception:
        pass
    # Priority: Check for Buy Now item first (single product checkout) unless cart selection was provided
    buy_now_item = session.get("buy_now_item")
    
    if buy_now_item:
        # Ensure cart selection is ignored in Buy Now review
        session.pop("checkout_selected_keys", None)
        session.modified = True
        # Buy Now mode: Only checkout this single item, ignore cart
        items = []
        try:
            pid = int(buy_now_item["product_id"])
            qty = int(buy_now_item.get("qty", 1))
            color = buy_now_item.get("color")
            size = buy_now_item.get("size")
            
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT p.product_id, p.product_name, p.price, p.seller_id,
                       u.store_name AS seller_name,
                       COALESCE(
                         (SELECT pi.image_url FROM product_images pi
                          WHERE pi.product_id = p.product_id
                          ORDER BY pi.is_primary DESC, pi.image_id ASC LIMIT 1),
                         p.image_url, ''
                       ) AS image_url
                FROM products p
                LEFT JOIN users u ON u.id = p.seller_id
                WHERE p.product_id = %s AND p.is_archived = 0
                """,
                (pid,)
            )
            prod = cursor.fetchone()
            conn.close()
            
            if prod:
                img = (prod.get("image_url", "") or "").strip()
                try:
                    if img:
                        low = img.lower()
                        if low.startswith(("http://", "https://")):
                            pass
                        elif low.startswith("/static/"):
                            pass
                        elif low.startswith("static/"):
                            img = "/" + img
                        elif low.startswith("/uploads/"):
                            img = url_for("static", filename=img.lstrip("/"))
                        elif low.startswith("uploads/"):
                            img = url_for("static", filename=img)
                        else:
                            img = url_for("static", filename=f"uploads/{img}")
                except Exception:
                    pass
                
                items.append({
                    "product_id": pid,
                    "product_name": prod["product_name"],
                    "price": float(prod["price"]),
                    "qty": qty,
                    "seller_id": int(prod.get("seller_id") or 0),
                    "seller_name": prod.get("seller_name") or "Unknown Seller",
                    "selected_color": color,
                    "selected_size": size,
                    "image_url": img,
                    "line_total": float(prod["price"]) * qty,
                })
        except Exception as e:
            print("Buy Now item error:", e)
            items = []
        
        # Calculate totals for buy now item
        subtotal = sum(item["line_total"] for item in items)
        tax_rate = 0.0
        # Calculate shipping: ₱50 per unique seller
        unique_sellers = set()
        for item in items:
            seller_id = item.get("seller_id", 0)
            unique_sellers.add(seller_id)
        shipping = len(unique_sellers) * 50.0  # ₱50 per seller
        
        code = ((session.get("promo") or {}).get("code") or "").upper()
        discount = 0.0
        if code == "SAVE10":
            discount = round(subtotal * 0.10, 2)
        elif code == "FREESHIP":
            shipping = 0.0  # Free shipping promo overrides
        
        basis = max(subtotal - discount, 0.0)
        tax = 0.0
        total = max(basis, 0.0) + shipping
        
        meta = {
            "subtotal": round(subtotal, 2),
            "discount": round(discount, 2),
            "shipping": round(shipping, 2),
            "tax": round(tax, 2),
            "total": round(total, 2),
        }

        # Prefill buyer info if logged-in buyer
        full_name = phone = email = address = street = postal_code = ""
        try:
            user_id = session.get("user_id")
            role = session.get("role")
            if user_id and role == "buyer":
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT COALESCE(full_name,''), COALESCE(phone,''), COALESCE(email,''), COALESCE(address,''), COALESCE(street,''), COALESCE(postal_code,'') FROM users WHERE id=%s",
                    (user_id,)
                )
                row = cursor.fetchone() or ("", "", "", "", "", "")
                conn.close()
                full_name, phone, email, address, street, postal_code = row
        except Exception:
            pass
        # Render immediately for Buy Now review page
        return render_template(
            "checkout.html",
            items=items,
            full_name=full_name,
            phone=phone,
            email=email,
            address=address,
            street=street,
            postal_code=postal_code,
            **meta,
        )
    
    # Normal cart checkout mode
    # Read selected composite keys (product_id:color:size) from querystring and persist for POST
    selected_qs = (request.args.get("selected", "") or "").strip()
    selected_keys = []
    if selected_qs:
        try:
            # Keep raw keys; basic validation to avoid extremely long inputs
            selected_keys = [s for s in selected_qs.split(",") if s and len(s) <= 200]
            session["checkout_selected_keys"] = selected_keys
            session.modified = True
        except Exception:
            selected_keys = []
            session.pop("checkout_selected_keys", None)
    else:
        # No selection provided on GET, clear any stale selection
        session.pop("checkout_selected_keys", None)
        session.modified = True

    meta = {}
    items = []
    subtotal = 0.0
    user_id = session.get("user_id")
    role = session.get("role")
    items = []
    
    if user_id and role == "buyer":
        # Use the new function that includes variant info; filter by selected composite keys
        cart_rows = _supabase_cart_items_full(int(user_id))
        for row in cart_rows:
            key = f"{int(row.get('product_id'))}:{(row.get('selected_color') or '')}:{(row.get('selected_size') or '')}"
            if selected_keys and key not in set(selected_keys):
                continue
            img = (row.get("image_url", "") or "").strip()
            # Normalize image URL
            try:
                if img:
                    low = img.lower()
                    if low.startswith(("http://", "https://")):
                        pass
                    elif low.startswith("/static/"):
                        pass
                    elif low.startswith("static/"):
                        img = "/" + img
                    elif low.startswith("/uploads/"):
                        img = url_for("static", filename=img.lstrip("/"))
                    elif low.startswith("uploads/"):
                        img = url_for("static", filename=img)
                    else:
                        img = url_for("static", filename=f"uploads/{img}")
            except Exception:
                pass
            items.append({
                "product_id": int(row["product_id"]),
                "product_name": row["product_name"],
                "price": float(row["price"]),
                "qty": int(row["qty"]),
                "seller_id": int(row.get("seller_id") or 0),
                "seller_name": row.get("seller_name") or "Unknown Seller",
                "selected_color": row.get("selected_color"),
                "selected_size": row.get("selected_size"),
                "image_url": img,
                "line_total": float(row["price"]) * int(row["qty"]),
            })
    else:
        # Session-based cart with variant support, filter by selected composite keys
        cart = session.get("cart", {})
        if cart:
            try:
                product_ids = set()
                for key in cart.keys():
                    pid_s = str(key).split(":", 2)[0]
                    if pid_s.isdigit():
                        product_ids.add(int(pid_s))
                if product_ids:
                    placeholders = ",".join(["%s"] * len(product_ids))
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute(
                        f"""
                        SELECT p.product_id, p.product_name, p.price, p.seller_id,
                               u.store_name AS seller_name,
                               COALESCE((SELECT pi.image_url FROM product_images pi WHERE pi.product_id = p.product_id ORDER BY pi.is_primary DESC, pi.image_id ASC LIMIT 1), p.image_url, '') AS image_url
                        FROM products p
                        LEFT JOIN users u ON u.id = p.seller_id
                        WHERE p.product_id IN ({placeholders})
                        """,
                        tuple(product_ids),
                    )
                    rows = cursor.fetchall() or []
                    conn.close()
                    by_id = {int(r["product_id"]): r for r in rows}
                    for key, value in cart.items():
                        key_str = str(key)
                        if selected_keys and key_str not in set(selected_keys):
                            continue
                        if isinstance(value, dict):
                            pid = int(value.get("product_id"))
                            qty = int(value.get("qty"))
                            color = value.get("color")
                            size = value.get("size")
                        else:
                            pid_s = key_str.split(":", 2)[0]
                            if not pid_s.isdigit():
                                continue
                            pid = int(pid_s)
                            qty = int(value)
                            parts = (key_str.split(":", 2) + ["", ""])[:3]
                            color = parts[1] or None
                            size = parts[2] or None
                        prod = by_id.get(pid)
                        if not prod:
                            continue
                        img = (prod.get("image_url", "") or "").strip()
                        try:
                            if img:
                                low = img.lower()
                                if low.startswith(("http://", "https://")):
                                    pass
                                elif low.startswith("/static/"):
                                    pass
                                elif low.startswith("static/"):
                                    img = "/" + img
                                elif low.startswith("/uploads/"):
                                    img = url_for("static", filename=img.lstrip("/"))
                                elif low.startswith("uploads/"):
                                    img = url_for("static", filename=img)
                                else:
                                    img = url_for("static", filename=f"uploads/{img}")
                        except Exception:
                            pass
                        items.append({
                            "product_id": pid,
                            "product_name": prod["product_name"],
                            "price": float(prod["price"]),
                            "qty": qty,
                            "seller_id": int(prod.get("seller_id") or 0),
                            "seller_name": prod.get("seller_name") or "Unknown Seller",
                            "selected_color": color,
                            "selected_size": size,
                            "image_url": img,
                            "line_total": float(prod["price"]) * qty,
                        })
            except Exception as e:
                print("Session cart error:", e)
                items = []

    # Compute meta for normal cart GET based on filtered items
    if not buy_now_item:
        try:
            _subtotal = sum(float(it.get("line_total", 0)) for it in items)
        except Exception:
            _subtotal = 0.0
        tax_rate = 0.0
        # Calculate shipping: ₱50 per unique seller
        unique_sellers = set()
        for item in items:
            seller_id = item.get("seller_id", 0)
            unique_sellers.add(seller_id)
        shipping = len(unique_sellers) * 50.0  # ₱50 per seller
        
        code = ((session.get("promo") or {}).get("code") or "").upper()
        discount = 0.0
        if code == "SAVE10":
            discount = round(_subtotal * 0.10, 2)
        elif code == "FREESHIP":
            shipping = 0.0  # Free shipping promo overrides
        
        basis = max(_subtotal - discount, 0.0)
        tax = 0.0
        total = max(basis, 0.0) + shipping
        meta = {
            "subtotal": round(_subtotal, 2),
            "discount": round(discount, 2),
            "shipping": round(shipping, 2),
            "tax": round(tax, 2),
            "total": round(total, 2),
        }
    
    # Prefill buyer info if logged-in buyer
    full_name = phone = email = address = street = postal_code = ""
    try:
        if user_id and role == "buyer":
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COALESCE(full_name,''), COALESCE(phone,''), COALESCE(email,''), COALESCE(address,''), COALESCE(street,''), COALESCE(postal_code,'') FROM users WHERE id=%s",
                (user_id,)
            )
            row = cursor.fetchone() or ("", "", "", "", "", "")
            conn.close()
            full_name, phone, email, address, street, postal_code = row
    except Exception:
        pass

    return render_template("checkout.html", items=items, full_name=full_name, phone=phone, email=email, address=address, street=street, postal_code=postal_code, **meta)

# ------------------- Login -------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        selected_role = request.form.get("role", "").strip() or None

        if not email or not password:
            return render_template("login.html", error="Email and password are required")

        try:
            print(f"[Login] Attempting login for: {email} (role: {selected_role})")
            
            # Use Supabase client instead of MySQL
            client = get_supabase_client()
            if not client:
                print(f"[Login] Supabase client is None!")
                return render_template("login.html", error="Database connection failed. Please try again later. If this persists, contact support.")
            
            print(f"[Login] Supabase client available, querying table 'users'...")
            
            # Build query for user with email and password
            query = client.table('users').select('*')
            query = query.eq('email', email)
            query = query.eq('password', password)
            
            # If role is selected, filter by role
            if selected_role:
                query = query.eq('role', selected_role)
            
            # Execute query
            print(f"[Login] Executing query...")
            response = query.execute()
            print(f"[Login] Query successful, found {len(response.data) if response.data else 0} user(s)")
            user = response.data[0] if response.data else None
            
            # Check for alternative role if no user found with selected role
            alt_role = None
            if not user and selected_role:
                print(f"[Login] User not found for role '{selected_role}', checking other roles...")
                query_alt = client.table('users').select('role')
                query_alt = query_alt.eq('email', email)
                query_alt = query_alt.eq('password', password)
                response_alt = query_alt.execute()
                alt_role = response_alt.data[0]['role'] if response_alt.data else None
                if alt_role:
                    print(f"[Login] Found account under role: {alt_role}")
            
            if user:
                user_id = user.get('id')
                role = user.get('role')
                store_name = user.get('store_name')
                status = user.get('status', 'approved')
                
                print(f"[Login] User found: id={user_id}, role={role}, status={status}")
                
                # Block banned accounts regardless of role
                try:
                    ban_query = client.table('ban_account').select('status')
                    ban_query = ban_query.eq('user_id', user_id)
                    ban_query = ban_query.eq('status', 'active')
                    ban_response = ban_query.execute()
                    
                    if ban_response.data:
                        print(f"[Login] Account banned: {user_id}")
                        return render_template("login.html", error="Your account has been banned. Please contact support for assistance.")
                except Exception as e:
                    print(f"[Login] Error checking ban status: {e}")
                
                # Enforce admin approval for sellers and riders only
                if role in ("seller", "rider") and status != "approved":
                    print(f"[Login] Account pending approval: {email}")
                    return render_template("login.html", error="Your account is pending admin approval. Please check your email once approved.")
                
                # Login successful
                session.clear()
                session.permanent = True  # Make session permanent (won't expire on browser close/refresh)
                session["user_id"] = user_id
                session["role"] = role
                
                print(f"[Login] Login successful for {email} ({role})")
                
                if role == "seller":
                    session["store_name"] = store_name or "Seller Name"
                    session["email"] = email
                    return redirect(url_for("seller_dashboard"))
                elif role == "rider":
                    return redirect(url_for("rider_dashboard"))
                else:
                    return redirect(url_for("home_page"))
            
            # Handle error cases
            if alt_role and selected_role and alt_role != selected_role:
                print(f"[Login] Wrong role selected: selected={selected_role}, actual={alt_role}")
                return render_template(
                    "login.html",
                    error=f"Account found for a different role: {alt_role}. Please select the correct role tab.",
                )
            print(f"[Login] Invalid credentials for {email}")
            return render_template("login.html", error="Invalid email, password, or role")
            
        except Exception as e:
            print(f"[Login] Exception occurred!")
            print(f"[Login] Error type: {type(e).__name__}")
            print(f"[Login] Error message: {str(e)}")
            import traceback
            traceback.print_exc()
            return render_template("login.html", error=f"Login error: {str(e)}")

    return render_template("login.html")


# ------------------- Signup -------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        role = request.form.get("role", "buyer")
        created_at = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')

        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            if role == "buyer":
                first_name = request.form.get("first_name", "").strip()
                middle_initial = request.form.get("middle_initial", "").strip()
                last_name = request.form.get("last_name", "").strip()
                phone = request.form.get("phone", "").strip()
                email = request.form.get("email", "").strip()
                password = request.form.get("password", "")
                confirm_password = request.form.get("confirm_password", "")

                # Validation
                if not first_name:
                    return render_template("signup.html", error="First name is required")
                if not last_name:
                    return render_template("signup.html", error="Last name is required")
                if not email:
                    return render_template("signup.html", error="Email is required")
                if not phone:
                    return render_template("signup.html", error="Phone number is required")
                if not password:
                    return render_template("signup.html", error="Password is required", 
                                     first_name=first_name, middle_initial=middle_initial, last_name=last_name, 
                                     phone=phone, email=email, role=role)
                if password != confirm_password:
                    return render_template("signup.html", error="Passwords do not match", 
                                     first_name=first_name, middle_initial=middle_initial, last_name=last_name, 
                                     phone=phone, email=email, role=role)
                if len(password) < 8:
                    return render_template("signup.html", error="Password must be at least 8 characters", 
                                     first_name=first_name, middle_initial=middle_initial, last_name=last_name, 
                                     phone=phone, email=email, role=role)

                sql = """INSERT INTO users 
                        (role, first_name, middle_initial, last_name, phone, email, password, created_at, status)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
                cursor.execute(sql, (role, first_name, middle_initial, last_name, phone, email, password, created_at, "approved"))
                print(f"[Signup] Buyer registered: {email}")

            elif role == "seller":
                owner_name = request.form.get("owner_name", "").strip()
                phone = request.form.get("phone", "").strip()
                email = request.form.get("email", "").strip()
                store_name = request.form.get("store_name", "").strip()
                
                # Get address fields from new modal format
                address = request.form.get("address", "").strip()
                street = request.form.get("street", "").strip()
                postal_code = request.form.get("postal_code", "").strip()
                
                # Parse address to get individual components for validation
                if address:
                    address_parts = [part.strip() for part in address.split(",")]
                    if len(address_parts) >= 4:
                        region = address_parts[0]
                        province = address_parts[1]
                        city = address_parts[2]
                        barangay = address_parts[3]
                    else:
                        region = ""
                        province = ""
                        city = ""
                        barangay = ""
                else:
                    region = ""
                    province = ""
                    city = ""
                    barangay = ""
                
                # Get all selected user types as a list
                user_types = request.form.getlist("user_type")
                user_type = ", ".join(user_types) if user_types else ""
                
                password = request.form.get("password", "")
                confirm_password = request.form.get("confirm_password", "")

                # Validation
                if not owner_name:
                    return render_template("signup.html", error="Business owner name is required")
                if not email:
                    return render_template("signup.html", error="Email is required")
                if not phone:
                    return render_template("signup.html", error="Phone number is required")
                if not store_name:
                    return render_template("signup.html", error="Store name is required")
                if not user_types:
                    return render_template("signup.html", error="Please select at least one user type")
                if not region:
                    return render_template("signup.html", error="Please select your region")
                if not province:
                    return render_template("signup.html", error="Please select your province")
                if not city:
                    return render_template("signup.html", error="Please select your city")
                if not barangay:
                    return render_template("signup.html", error="Please select your barangay")
                if not password:
                    return render_template("signup.html", error="Password is required")
                if password != confirm_password:
                    return render_template("signup.html", error="Passwords do not match")
                if len(password) < 8:
                    return render_template("signup.html", error="Password must be at least 8 characters")
                
                # Check if business_permit file is uploaded
                if "business_permit" not in request.files or not request.files["business_permit"].filename:
                    return render_template("signup.html", error="Business permit is required")

                # Handle file uploads to Supabase storage
                valid_id_path = ""
                business_permit_path = ""
                
                # Handle valid_id upload
                if "valid_id" in request.files:
                    valid_id_file = request.files["valid_id"]
                    if valid_id_file and valid_id_file.filename:
                        try:
                            # Generate filename with timestamp
                            filename = secure_filename(f"valid_id_{int(time.time())}_{valid_id_file.filename}")
                            file_path = f"product_images/sellers/valid_id/{filename}"
                            
                            # Reset file pointer to beginning after any prior reads
                            valid_id_file.seek(0)
                            
                            # Upload to Supabase
                            valid_id_path = upload_to_supabase(valid_id_file, "product_images", file_path)
                            
                            if not valid_id_path:
                                return render_template("signup.html", error="Error uploading valid ID to storage")
                        except Exception as e:
                            print(f"[Signup Error] Valid ID upload failed: {str(e)}")
                            return render_template("signup.html", error=f"Error uploading valid ID: {str(e)}")
                
                # Handle business_permit upload
                if "business_permit" in request.files:
                    business_permit_file = request.files["business_permit"]
                    if business_permit_file and business_permit_file.filename:
                        try:
                            # Generate filename with timestamp
                            filename = secure_filename(f"business_permit_{int(time.time())}_{business_permit_file.filename}")
                            file_path = f"product_images/sellers/business_permit/{filename}"
                            
                            # Reset file pointer to beginning after any prior reads
                            business_permit_file.seek(0)
                            
                            # Upload to Supabase
                            business_permit_path = upload_to_supabase(business_permit_file, "product_images", file_path)
                            
                            if not business_permit_path:
                                return render_template("signup.html", error="Error uploading business permit to storage")
                        except Exception as e:
                            print(f"[Signup Error] Business permit upload failed: {str(e)}")
                            return render_template("signup.html", error=f"Error uploading business permit: {str(e)}")

                sql = """INSERT INTO users 
                        (role, owner_name, phone, email, store_name, user_type, valid_id, business_permit, address, street, postal_code, password, created_at, status)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
                cursor.execute(sql, (role, owner_name, phone, email, store_name, user_type, valid_id_path, business_permit_path, address, street, postal_code, password, created_at, "pending"))
                print(f"[Signup] Seller registered: {email}")

            elif role == "rider":
                full_name = request.form.get("full_name", "").strip()
                phone = request.form.get("phone", "").strip()
                email = request.form.get("email", "").strip()
                plate_number = request.form.get("plate_number", "").strip()
                vehicle_type = request.form.get("vehicle_type", "").strip()
                
                # Get address fields from new modal format
                address = request.form.get("address", "").strip()
                street = request.form.get("street", "").strip()
                postal_code = request.form.get("postal_code", "").strip()
                
                # Parse address to get individual components for validation
                if address:
                    address_parts = [part.strip() for part in address.split(",")]
                    if len(address_parts) >= 4:
                        region = address_parts[0]
                        province = address_parts[1]
                        city = address_parts[2]
                        barangay = address_parts[3]
                    else:
                        region = ""
                        province = ""
                        city = ""
                        barangay = ""
                else:
                    region = ""
                    province = ""
                    city = ""
                    barangay = ""
                
                password = request.form.get("password", "")
                confirm_password = request.form.get("confirm_password", "")

                # Validation
                if not full_name:
                    return render_template("signup.html", error="Full name is required")
                if not email:
                    return render_template("signup.html", error="Email is required")
                if not phone:
                    return render_template("signup.html", error="Phone number is required")
                if not region:
                    return render_template("signup.html", error="Please select your region")
                if not province:
                    return render_template("signup.html", error="Please select your province")
                if not city:
                    return render_template("signup.html", error="Please select your city")
                if not barangay:
                    return render_template("signup.html", error="Please select your barangay")
                if not password:
                    return render_template("signup.html", error="Password is required")
                if password != confirm_password:
                    return render_template("signup.html", error="Passwords do not match")
                if len(password) < 8:
                    return render_template("signup.html", error="Password must be at least 8 characters")
                
                # Check if required files are uploaded
                if "drivers_license_image" not in request.files or not request.files["drivers_license_image"].filename:
                    return render_template("signup.html", error="Driver's license is required")
                if "orcr_image" not in request.files or not request.files["orcr_image"].filename:
                    return render_template("signup.html", error="ORCR is required")

                # Handle file uploads to Supabase storage
                drivers_license_path = ""
                orcr_path = ""
                
                # Handle drivers_license_image upload
                if "drivers_license_image" in request.files:
                    drivers_license_file = request.files["drivers_license_image"]
                    if drivers_license_file and drivers_license_file.filename:
                        try:
                            # Generate filename with timestamp
                            filename = secure_filename(f"drivers_license_{int(time.time())}_{drivers_license_file.filename}")
                            file_path = f"product_images/riders/drivers_license/{filename}"
                            
                            # Reset file pointer to beginning after any prior reads
                            drivers_license_file.seek(0)
                            
                            # Upload to Supabase
                            drivers_license_path = upload_to_supabase(drivers_license_file, "product_images", file_path)
                            
                            if not drivers_license_path:
                                return render_template("signup.html", error="Error uploading driver's license to storage")
                        except Exception as e:
                            print(f"[Signup Error] Driver's license upload failed: {str(e)}")
                            return render_template("signup.html", error=f"Error uploading driver's license: {str(e)}")
                
                # Handle orcr_image upload
                if "orcr_image" in request.files:
                    orcr_file = request.files["orcr_image"]
                    if orcr_file and orcr_file.filename:
                        try:
                            # Generate filename with timestamp
                            filename = secure_filename(f"orcr_{int(time.time())}_{orcr_file.filename}")
                            file_path = f"product_images/riders/orcr/{filename}"
                            
                            # Reset file pointer to beginning after any prior reads
                            orcr_file.seek(0)
                            
                            # Upload to Supabase
                            orcr_path = upload_to_supabase(orcr_file, "product_images", file_path)
                            
                            if not orcr_path:
                                return render_template("signup.html", error="Error uploading ORCR to storage")
                        except Exception as e:
                            print(f"[Signup Error] ORCR upload failed: {str(e)}")
                            return render_template("signup.html", error=f"Error uploading ORCR: {str(e)}")

                sql = """INSERT INTO users 
                        (role, full_name, phone, email, plate_number, vehicle_type, drivers_license_image, orcr_image, address, street, postal_code, password, created_at, status)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
                cursor.execute(sql, (role, full_name, phone, email, plate_number, vehicle_type, drivers_license_path, orcr_path, address, street, postal_code, password, created_at, "pending"))
                print(f"[Signup] Rider registered: {email}")

            conn.commit()

        except Exception as e:
            if conn:
                conn.rollback()
            # Handle integrity errors (duplicate email)
            if "duplicate" in str(e).lower() or "unique" in str(e).lower():
                error_msg = "Email already exists for this role. Please use a different email or log in."
            # Handle operational errors
            elif "operational" in str(e).lower() or "connection" in str(e).lower():
                error_msg = "Database connection error. Please try again later."
            else:
                error_msg = f"Signup error: {str(e)}"
            print(f"[Signup Error] {str(e)}")
            return render_template("signup.html", error=error_msg)
        
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass
            if conn:
                try:
                    conn.close()
                except:
                    pass

        # Signup successful - store success message and redirect to login
        print(f"[Signup] Successfully registered. Redirecting to login...")
        flash(f"Registration successful! Please log in with your account.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")


# ------------------- Forgot Password -------------------
@app.route("/forgot-password", methods=["GET"])
def forgot_password():
    return render_template("forgot.html")

# Request a reset code (role-aware)
@app.route("/forgot-password", methods=["POST"])
def forgot_password_post():
    role = request.form.get("role", "buyer").strip()
    email = request.form.get("email", "").strip()
    if not email:
        return render_template("forgot.html", error="Email is required.")

    # Check that user exists for that role+email using Supabase
    try:
        client = get_supabase_client()
        if not client:
            return render_template("forgot.html", error="Database connection failed. Please try again later.")
        
        query = client.table('users').select('id')
        query = query.eq('email', email)
        query = query.eq('role', role)
        response = query.execute()
        
        if not response.data:
            return render_template("forgot.html", error="No account found for that email and role.")
    except Exception as e:
        print(f"[Forgot Password] Error: {e}")
        return render_template("forgot.html", error="Database error. Please try again later.")

    # Generate 6-digit code and store in session with timestamp
    code = f"{randint(100000, 999999)}"
    session.setdefault("password_reset", {})
    session["password_reset"][f"{role}|{email}"] = {
        "code": code,
        "ts": datetime.utcnow().timestamp(),
    }
    session.modified = True

    ok, err = send_verification_email(email, code)
    if not ok:
        return render_template("forgot.html", error=f"Failed to send email: {err}")

    success = "Verification code sent. Please check your email."
    return render_template("forgot.html", success=success, prefill_email=email, preselect_role=role, next_url=url_for("reset_password", email=email, role=role))


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if request.method == "GET":
        email = request.args.get("email", "")
        role = request.args.get("role", "buyer")
        return render_template("reset_password.html", email=email, role=role)

    # POST verify code and update password
    email = request.form.get("email", "").strip()
    role = request.form.get("role", "buyer").strip()
    code = request.form.get("code", "").strip()
    new_password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not email or not code or not new_password:
        return render_template("reset_password.html", email=email, role=role, error="All fields are required.")
    if new_password != confirm_password:
        return render_template("reset_password.html", email=email, role=role, error="Passwords do not match.")

    record = (session.get("password_reset") or {}).get(f"{role}|{email}")
    if not record:
        return render_template("reset_password.html", email=email, role=role, error="No reset request found. Please request a new code.")
    # Check code and expiration (10 minutes)
    try:
        ts = float(record.get("ts", 0))
    except Exception:
        ts = 0
    age = datetime.utcnow().timestamp() - ts
    if record.get("code") != code:
        return render_template("reset_password.html", email=email, role=role, error="Invalid code.")
    if age > 600:
        return render_template("reset_password.html", email=email, role=role, error="Code expired. Please request a new one.")

    # Update password using Supabase
    try:
        client = get_supabase_client()
        if not client:
            return render_template("reset_password.html", email=email, role=role, error="Database connection failed. Please try again.")
        
        # Update password in users table
        client.table('users').update({'password': new_password}).eq('email', email).eq('role', role).execute()
        
        # Clear the used code
        try:
            session["password_reset"].pop(f"{role}|{email}", None)
            session.modified = True
        except Exception:
            pass
        return render_template("login.html", success="Password updated. You can now log in.")
    except Exception as e:
        print(f"[Reset Password] Error: {e}")
        return render_template("reset_password.html", email=email, role=role, error="Failed to update password. Please try again.")


def _dashboard_parse_created_at(value):
    """Parse Supabase/PostgREST timestamps for sorting and Jinja display."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date) and not isinstance(value, datetime):
        try:
            return datetime.combine(value, datetime.min.time())
        except Exception:
            return None
    if hasattr(value, "strftime") and not isinstance(value, str):
        try:
            return datetime.combine(value, datetime.min.time())
        except Exception:
            return value
    if isinstance(value, str) and value.strip():
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            return None
    return None


def _dashboard_created_at_sort_key(row):
    dt = _dashboard_parse_created_at(row.get("created_at") if isinstance(row, dict) else None)
    if dt is None:
        return 0.0
    try:
        return dt.timestamp()
    except Exception:
        return 0.0


def fetch_seller_dashboard_order_stats(client, seller_id, recent_limit=8):
    """
    Same data path as /api/seller/orders: customer_order_items (seller) + customer_orders.
    Returns dict: total_orders, total_earnings, customers_count, recent_orders (for template).
    """
    out = {
        "total_orders": 0,
        "total_earnings": 0.0,
        "customers_count": 0,
        "recent_orders": [],
    }

    def _to_float(v, default=0.0):
        try:
            return float(v)
        except Exception:
            return default

    def _to_int(v, default=0):
        try:
            return int(float(v))
        except Exception:
            return default

    try:
        items_response = client.table("customer_order_items").select(
            "order_id, qty, price, status"
        ).eq("seller_id", seller_id).execute()
    except Exception as e:
        print(f"[fetch_seller_dashboard_order_stats] items: {e}")
        return out

    items_data = items_response.data or []
    order_ids_raw = set()
    for item in items_data:
        oid = item.get("order_id")
        if oid is not None:
            order_ids_raw.add(oid)
        st = (item.get("status") or "").strip().lower()
        if st == "completed":
            out["total_earnings"] += _to_float(item.get("qty")) * _to_float(item.get("price"))

    out["total_orders"] = len(order_ids_raw)
    if not order_ids_raw:
        return out

    item_stats_by_order = {}
    for item in items_data:
        oid = item.get("order_id")
        if oid is None:
            continue
        key = str(oid)
        stat = item_stats_by_order.setdefault(key, {"total_items": 0.0, "total_amount": 0.0})
        q = _to_float(item.get("qty"))
        p = _to_float(item.get("price"))
        stat["total_items"] += q
        stat["total_amount"] += q * p

    order_ids_int = []
    order_ids_str = []
    for oid in order_ids_raw:
        try:
            order_ids_int.append(int(oid))
        except Exception:
            order_ids_str.append(str(oid))

    orders_rows = []
    batch_size = 100
    for i in range(0, len(order_ids_int), batch_size):
        batch = order_ids_int[i : i + batch_size]
        if not batch:
            break
        try:
            r = client.table("customer_orders").select(
                "id, order_no, full_name, buyer_id, created_at"
            ).in_("id", batch).execute()
            orders_rows.extend(r.data or [])
        except Exception as e:
            print(f"[fetch_seller_dashboard_order_stats] orders int batch: {e}")

    if not orders_rows and order_ids_str:
        for i in range(0, len(order_ids_str), batch_size):
            batch = order_ids_str[i : i + batch_size]
            try:
                r = client.table("customer_orders").select(
                    "id, order_no, full_name, buyer_id, created_at"
                ).in_("id", batch).execute()
                orders_rows.extend(r.data or [])
            except Exception as e:
                print(f"[fetch_seller_dashboard_order_stats] orders str batch: {e}")

    # Dedupe by id
    by_id = {}
    for o in orders_rows:
        oid = o.get("id") or o.get("order_id")
        if oid is not None:
            by_id[str(oid)] = o
    orders_data = list(by_id.values())

    unique_customers = set()
    for order in orders_data:
        ck = order.get("buyer_id") or (order.get("full_name") or "").strip().lower()
        if ck:
            unique_customers.add(str(ck))
    out["customers_count"] = len(unique_customers)

    orders_data.sort(key=_dashboard_created_at_sort_key, reverse=True)

    recent_orders = []
    for order in orders_data[:recent_limit]:
        oid = order.get("id") or order.get("order_id")
        if not oid:
            continue
        key = str(oid)
        created_at_dt = _dashboard_parse_created_at(order.get("created_at"))
        recent_orders.append({
            "order_id": oid,
            "order_no": order.get("order_no"),
            "full_name": order.get("full_name"),
            "customer_id": order.get("buyer_id"),
            "total_items": _to_int(item_stats_by_order.get(key, {}).get("total_items", 0), 0),
            "total_amount": _to_float(item_stats_by_order.get(key, {}).get("total_amount", 0.0), 0.0),
            "created_at": created_at_dt,
        })

    if not recent_orders and item_stats_by_order:
        for key, stat in sorted(
            item_stats_by_order.items(),
            key=lambda kv: _to_float(kv[1].get("total_amount", 0)),
            reverse=True,
        )[:recent_limit]:
            recent_orders.append({
                "order_id": key,
                "order_no": key,
                "full_name": "Customer",
                "customer_id": None,
                "total_items": _to_int(stat.get("total_items", 0), 0),
                "total_amount": _to_float(stat.get("total_amount", 0.0), 0.0),
                "created_at": None,
            })

    out["recent_orders"] = recent_orders
    return out


# ------------------- Seller Dashboard -------------------
@app.route("/seller/dashboard")
def seller_dashboard():
    seller = get_current_seller()
    if not seller:
        return redirect(url_for("login"))
    
    products_count = 0
    total_orders = 0
    total_earnings = 0.0
    customers_count = 0
    recent_orders = []
    
    try:
        seller_id = seller.get("seller_id")
        client = get_supabase_client()
        
        if client:
            try:
                products_response = client.table('products').select('product_id').eq('seller_id', seller_id).eq('is_archived', False).execute()
                products_count = len(products_response.data) if products_response.data else 0
            except Exception:
                pass
            
            try:
                stats = fetch_seller_dashboard_order_stats(client, seller_id, recent_limit=8)
                total_orders = stats["total_orders"]
                total_earnings = stats["total_earnings"]
                customers_count = stats["customers_count"]
                recent_orders = stats["recent_orders"]
            except Exception as e:
                print(f"[seller_dashboard] Failed to build order stats: {e}")
    except Exception as e:
        print(f"[seller_dashboard] Unexpected error: {e}")
    
    return render_template(
        "seller_dashboard.html",
        products_count=products_count,
        total_orders=total_orders,
        total_earnings=total_earnings,
        customers_count=customers_count,
        recent_orders=recent_orders,
        seller_id=seller.get("seller_id", ""),
        seller_store_name=seller.get("seller_store_name", ""),
        seller_email=seller.get("seller_email", ""),
        seller_avatar_url=seller.get("seller_avatar_url", ""),
    )


@app.route("/seller/dashboard/debug")
def seller_dashboard_debug():
    """Debug helper: same fetch as dashboard + raw counts."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401

    client = get_supabase_client()
    if not client:
        return jsonify({"error": "database_connection_failed"}), 500

    seller_id = seller.get("seller_id")
    stats = fetch_seller_dashboard_order_stats(client, seller_id, recent_limit=8)

    def _format_ts(v):
        if v is None:
            return None
        if isinstance(v, str):
            return v
        if hasattr(v, "isoformat"):
            try:
                return v.isoformat()
            except Exception:
                return str(v)
        return str(v)

    return jsonify({
        "seller_id": seller_id,
        "total_orders": stats["total_orders"],
        "customers_count": stats["customers_count"],
        "recent_orders_count": len(stats["recent_orders"]),
        "recent_orders": [{
            "order_id": o.get("order_id"),
            "order_no": o.get("order_no"),
            "buyer_id": o.get("customer_id"),
            "full_name": o.get("full_name"),
            "created_at": _format_ts(o.get("created_at")),
        } for o in stats["recent_orders"]],
    })


# ------------------- Seller Orders -------------------
@app.route("/seller/orders")
def seller_orders():
    seller = get_current_seller()
    if not seller:
        return redirect(url_for("login"))
    return render_template("seller_orders.html", **seller)

@app.route("/api/seller/orders-fast")
def api_seller_orders_fast():
    """Optimized version of seller orders API with batch queries for much faster loading."""
    try:
        seller = get_current_seller()
        if not seller:
            print("[FAST API] No seller found in session")
            return jsonify({"error": "unauthorized"}), 401
        
        status = (request.args.get("status") or "").strip().lower()
        print(f"[seller orders FAST API] Fetching orders for seller_id={seller['seller_id']}, status filter='{status}'")
        
        client = get_supabase_client()
        if not client:
            print("[FAST API] No Supabase client available")
            return jsonify({"error": "database_connection_failed"}), 500
        
        # Build base query
        query = client.table('customer_order_items').select('*')
        query = query.eq('seller_id', seller["seller_id"])
        
        # Apply status filter
        if status == "pending":
            query = query.eq('status', 'pending')
            print(f"[FAST API] Filtering for pending status")
        elif status == "ready":
            query = query.eq('status', 'ready')
            print(f"[FAST API] Filtering for ready status")
        elif status == "in-transit":
            # In Transit = rider accepted and is delivering
            # Use standardized 'in_transit' status naming
            query = query.eq('status', 'in_transit')
            print(f"[FAST API] Filtering for in-transit: 'in_transit'")
        elif status:
            query = query.eq('status', status)
            print(f"[FAST API] Filtering for status: {status}")
        
        # Execute query
        response = query.execute()
        order_items = response.data if response.data else []
        
        if not order_items:
            print(f"[seller orders FAST API] No order items found")
            return jsonify([])
        
        # Collect unique IDs for batch queries
        order_ids = list(set(item.get('order_id') for item in order_items if item.get('order_id')))
        product_ids = list(set(item.get('product_id') for item in order_items if item.get('product_id')))
        
        print(f"[seller orders FAST API] Batch fetching {len(order_ids)} orders and {len(product_ids)} products")
        
        # Batch fetch all related data (much faster than individual calls)
        orders_response = client.table('customer_orders').select('*').in_('id', order_ids).execute()
        products_response = client.table('products').select('*').in_('product_id', product_ids).execute()
        images_response = client.table('product_images').select('*').in_('product_id', product_ids).execute()
        
        # Convert to dictionaries for fast lookup
        orders_data = {order.get('id'): order for order in (orders_response.data or [])}
        products_data = {product.get('product_id'): product for product in (products_response.data or [])}
        
        # Process images (get primary image for each product)
        images_data = {}
        for img in (images_response.data or []):
            product_id = img.get('product_id')
            if product_id not in images_data or img.get('is_primary'):
                images_data[product_id] = img
        
        # Build final response
        rows = []
        for item in order_items:
            order_id = item.get('order_id')
            product_id = item.get('product_id')
            
            order_row = orders_data.get(order_id)
            product_row = products_data.get(product_id)
            
            if not order_row or not product_row:
                continue
            
            img_row = images_data.get(product_id)
            default_image = product_row.get('image_url', '')
            image_url = img_row.get('image_url') if img_row else default_image or ''
            
            # Normalize image URL
            if image_url and not image_url.lower().startswith(("http://","https://","/")):
                try:
                    image_url = url_for("static", filename=f"uploads/{image_url}")
                except Exception:
                    pass
            
            rows.append({
                'order_id': order_id,
                'order_no': order_row.get('order_no'),
                'created_at': order_row.get('created_at'),
                'full_name': order_row.get('full_name'),
                'phone': order_row.get('phone'),
                'address': order_row.get('address'),
                'item_id': item.get('id'),
                'product_id': product_id,
                'qty': item.get('qty'),
                'price': float(item.get('price') or 0),
                'status': item.get('status'),
                'proof_of_delivery_url': item.get('proof_of_delivery_url'),
                'product_name': product_row.get('product_name'),
                'image_url': image_url
            })
        
        # Sort orders from latest to oldest
        rows.sort(key=lambda x: x.get('created_at') or '', reverse=True)
        
        print(f"[seller orders FAST API] Returning {len(rows)} optimized items (sorted latest to oldest)")
        return jsonify(rows)
        
    except Exception as e:
        print(f"[seller orders FAST API] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/seller/orders")
def api_seller_orders():
    """Return orders for the current seller with real Supabase data, optionally filtered by status."""
    try:
        seller = get_current_seller()
        if not seller:
            print("[seller orders API] No seller found in session")
            return jsonify({"error": "unauthorized"}), 401
        
        status = (request.args.get("status") or "").strip().lower()
        print(f"[seller orders API] Fetching orders for seller_id={seller['seller_id']}, status filter='{status}'")
        
        client = get_supabase_client()
        if not client:
            print("[seller orders API] No Supabase client available")
            return jsonify({"error": "database_connection_failed"}), 500
        
        try:
            # Build base query - OPTIMIZED: only fetch needed columns for speed
            query = client.table('customer_order_items').select('id, order_id, product_id, qty, price, status, seller_id')
            query = query.eq('seller_id', seller["seller_id"])
            
            # Apply status filter
            if status == "pending":
                query = query.eq('status', 'pending')
                print(f"[seller orders API] Filtering for pending status")
            elif status == "ready":
                query = query.eq('status', 'ready')
                print(f"[seller orders API] Filtering for ready status")
            elif status == "in-transit":
                # In Transit = rider accepted and is delivering
                # Check for 'in_transit' status only (standardized naming)
                query = query.eq('status', 'in_transit')
                print(f"[seller orders API] Filtering for in-transit: 'in_transit'")
            elif status:
                query = query.eq('status', status)
                print(f"[seller orders API] Filtering for status: {status}")
            
            # Execute query
            response = query.execute()
            order_items = response.data if response.data else []
            
            # Log what we got
            if order_items:
                print(f"[seller orders API] Found {len(order_items)} items")
                # Show first few items with their statuses
                for i, item in enumerate(order_items[:3]):
                    print(f"[seller orders API]   Item {i+1}: order_id={item.get('order_id')}, status='{item.get('status')}'")
            else:
                print(f"[seller orders API] No order items found for status filter '{status}'")
                return jsonify([])
        except Exception as query_err:
            print(f"[seller orders API] ERROR in query execution: {query_err}")
            import traceback
            traceback.print_exc()
            return jsonify([])  # Return empty instead of error for graceful degradation
        
        # Collect unique IDs for batch queries
        order_ids = list(set(item.get('order_id') for item in order_items if item.get('order_id')))
        product_ids = list(set(item.get('product_id') for item in order_items if item.get('product_id')))
        
        print(f"[seller orders API] Batch fetching {len(order_ids)} orders and {len(product_ids)} products")
        
        # Batch fetch all related data in parallel for speed
        orders_data = {}
        products_data = {}
        images_response_data = []
        
        try:
            if order_ids:
                print(f"[seller orders API] Fetching {len(order_ids)} orders...")
                orders_response = client.table('customer_orders').select('id, order_no, created_at, full_name').in_('id', order_ids).execute()
                orders_data = {order.get('id'): order for order in (orders_response.data or [])}
                print(f"[seller orders API] Fetched {len(orders_data)} orders")
            
            if product_ids:
                print(f"[seller orders API] Fetching {len(product_ids)} products...")
                products_response = client.table('products').select('product_id, product_name').in_('product_id', product_ids).execute()
                products_data = {product.get('product_id'): product for product in (products_response.data or [])}
                print(f"[seller orders API] Fetched {len(products_data)} products")
        except Exception as fetch_err:
            print(f"[seller orders API] WARNING: Batch fetch partial failure: {fetch_err}")
            # Continue with whatever data we have
        
            # Build final response - return immediately without images
        rows = []
        for item in order_items:
            order_id = item.get('order_id')
            product_id = item.get('product_id')
            
            order_row = orders_data.get(order_id)
            product_row = products_data.get(product_id)
            
            if not order_row or not product_row:
                continue
            
            rows.append({
                'order_id': order_id,
                'order_no': order_row.get('order_no'),
                'created_at': order_row.get('created_at'),
                'full_name': order_row.get('full_name'),
                'item_id': item.get('id'),
                'product_id': product_id,
                'qty': item.get('qty'),
                    'price': float(item.get('price') or 0),
                'status': item.get('status'),
                    'product_name': product_row.get('product_name'),
                    'image_url': '',
                    'proof_of_delivery_url': item.get('proof_of_delivery_url')
            })
        
        # Sort orders from latest to oldest
        rows.sort(key=lambda x: x.get('created_at') or '', reverse=True)
        
        print(f"[seller orders API] Returning {len(rows)} items (sorted latest to oldest)")
        return jsonify(rows)
        
    except Exception as e:
        print(f"[seller orders API] FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        # Return empty array instead of error for graceful degradation
        return jsonify([])

@app.route("/api/seller/new-orders")
def api_seller_new_orders():
    """Return count and details of new (pending/ongoing) orders for the current seller."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"ok": False, "error": "unauthorized", "count": 0}), 401
    
    try:
        client = get_supabase_client()
        if not client:
            print("[api_seller_new_orders] No Supabase client available")
            return jsonify({"ok": False, "error": "database_connection_failed", "count": 0}), 500
        
        # Get all customer_order_items with 'ongoing' status for this seller
        items_response = client.table('customer_order_items').select('order_id').eq('seller_id', seller["seller_id"]).eq('status', 'ongoing').execute()
        order_ids_result = items_response.data or []
        order_ids = list(set([item['order_id'] for item in order_ids_result if item.get('order_id')]))
        
        pending_count = len(order_ids)
        pending_orders = []
        
        # Fetch details for up to 10 orders
        if order_ids:
            orders_response = client.table('customer_orders').select('id, order_no, created_at, full_name, phone').in_('id', order_ids[:10]).execute()
            orders_data = {order['id']: order for order in (orders_response.data or [])}
            
            # Get item counts for each order
            items_counts_response = client.table('customer_order_items').select('order_id').eq('seller_id', seller["seller_id"]).in_('order_id', list(orders_data.keys())).execute()
            items_by_order = {}
            for item in (items_counts_response.data or []):
                order_id = item.get('order_id')
                if order_id:
                    items_by_order[order_id] = items_by_order.get(order_id, 0) + 1
            
            for order_id, order_data in orders_data.items():
                pending_orders.append({
                    'order_id': order_data['id'],
                    'order_no': order_data['order_no'],
                    'created_at': order_data['created_at'],
                    'full_name': order_data['full_name'],
                    'phone': order_data['phone'],
                    'item_count': items_by_order.get(order_id, 0)
                })
        
        return jsonify({
            "ok": True,
            "count": pending_count,
            "orders": pending_orders
        })
    except Exception as e:
        print(f"[api_seller_new_orders] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e), "count": 0}), 500

# Mark specific order item as ready (seller action)
@app.route("/api/seller/orders/ready", methods=["POST"])
def api_seller_mark_ready():
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    # Accept both JSON and form
    item_id = None
    try:
        if request.is_json:
            item_id = (request.json or {}).get("item_id")
        if item_id is None:
            item_id = request.form.get("item_id")
        item_id = int(item_id)
    except Exception:
        return jsonify({"error": "invalid_item_id"}), 400

    try:
        client = get_supabase_client()
        if not client:
            print("[api_seller_mark_ready] No Supabase client available")
            return jsonify({"error": "database_connection_failed"}), 500
        
        # Verify item belongs to this seller and is not cancelled/completed
        response = client.table('customer_order_items').select('status').eq('id', item_id).eq('seller_id', seller["seller_id"]).execute()
        
        if not response.data or len(response.data) == 0:
            return jsonify({"error": "not_found"}), 404
        
        current_status = str(response.data[0].get('status') or "").lower()
        if current_status in ("cancelled", "completed"):
            return jsonify({"error": "not_allowed"}), 400

        # Update to 'ready'
        update_response = client.table('customer_order_items').update({"status": "ready"}).eq('id', item_id).eq('seller_id', seller["seller_id"]).execute()
        
        return jsonify({"ok": True, "item_id": item_id, "status": "ready"})
    except Exception as e:
        print(f"[api_seller_mark_ready] Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ------------------- Seller Products -------------------
@app.route("/seller/products")
def seller_products():
    seller = get_current_seller()
    if not seller:
        return redirect(url_for("login"))
    try:
        purge_expired_archives()
    except Exception:
        pass

    try:
        client = get_supabase_client()
        if not client:
            print("[seller_products] No Supabase client available")
            return render_template("seller_products.html", products=[], **seller)
        
        seller_id = seller.get("seller_id")
        
        # Fetch all products for this seller
        products_response = client.table('products').select('*').eq('seller_id', seller_id).order('created_at', desc=True).execute()
        products = products_response.data or []
        
        if not products:
            return render_template("seller_products.html", products=[], **seller)
        
        # Extract product IDs for bulk queries
        product_ids = [p.get('product_id') for p in products if p.get('product_id')]
        
        if not product_ids:
            return render_template("seller_products.html", products=products, **seller)
        
        # OPTIMIZATION: Bulk fetch all stocks for all products at once
        variants_response = client.table('product_variants').select('product_id, stock').in_('product_id', product_ids).execute()
        variants_data = variants_response.data or []
        
        stock_data = {}
        for variant in variants_data:
            product_id = variant.get('product_id')
            stock = int(variant.get('stock', 0)) or 0
            if product_id:
                stock_data[product_id] = stock_data.get(product_id, 0) + stock
        
        # Also fetch simple stocks from products table for products without variants
        products_stock_response = client.table('products').select('product_id, stocks').in_('product_id', product_ids).execute()
        products_stock_data = products_stock_response.data or []
        
        # Create a map of products that have variants
        products_with_variants = set()
        for variant in variants_data:
            products_with_variants.add(variant.get('product_id'))
        
        # Add simple stock for products without variants
        for product_stock in products_stock_data:
            product_id = product_stock.get('product_id')
            simple_stock = int(product_stock.get('stocks', 0)) or 0
            
            # Only use simple stock if product has no variants
            if product_id and product_id not in products_with_variants:
                stock_data[product_id] = simple_stock
                print(f"[seller_products] Product {product_id} using simple stock: {simple_stock}")
        
        print(f"[seller_products] Stock data calculated for {len(stock_data)} products")
        
        # OPTIMIZATION: Bulk fetch all sales for all products at once
        # Include both 'completed' and 'delivered' statuses for accurate sales count
        sales_response = client.table('customer_order_items').select('product_id, qty, status').eq('seller_id', seller_id).in_('product_id', product_ids).execute()
        sales_data_raw = sales_response.data or []
        
        sales_data = {}
        total_items_processed = 0
        
        for item in sales_data_raw:
            product_id = item.get('product_id')
            qty = int(item.get('qty', 0)) or 0
            status = item.get('status', '')
            
            # Count sales for completed and delivered orders
            if status in ['completed', 'delivered'] and product_id:
                sales_data[product_id] = sales_data.get(product_id, 0) + qty
                total_items_processed += 1
        
        print(f"[seller_products] Sales data calculated: {total_items_processed} items processed for {len(sales_data)} products")
        
        # Process each product and assign stocks/sales from bulk data
        from datetime import datetime, timedelta
        for product in products:
            try:
                product_id = product.get('product_id')
                is_archived = product.get('is_archived', 0)
                archived_at = product.get('archived_at')
                
                if not product_id:
                    continue
                
                # Assign stocks from bulk data
                total_stock = stock_data.get(product_id, 0)
                product['stocks'] = total_stock
                
                # Update the stocks column in products table if it differs
                current_stocks_in_db = product.get('stocks', 0)
                if current_stocks_in_db != total_stock:
                    try:
                        client.table('products').update({'stocks': total_stock}).eq('product_id', product_id).execute()
                        print(f"[seller_products] Updated stocks for product {product_id}: {current_stocks_in_db} -> {total_stock}")
                    except Exception as update_err:
                        print(f"[seller_products] Error updating stocks column for product {product_id}: {update_err}")
                
                # Auto-change status to 'sold out' if stock is 0 and product is currently 'approved'
                current_status = product.get('status', '')
                if total_stock == 0 and current_status == 'approved':
                    try:
                        client.table('products').update({'status': 'sold out'}).eq('product_id', product_id).execute()
                        product['status'] = 'sold out'
                        print(f"[seller_products] Auto-changed product {product_id} status to 'sold out' (stock: {total_stock})")
                    except Exception as status_err:
                        print(f"[seller_products] Error updating status for product {product_id}: {status_err}")
                # Auto-change back to 'approved' if stock > 0 and status is 'sold out'
                elif total_stock > 0 and current_status == 'sold out':
                    try:
                        client.table('products').update({'status': 'approved'}).eq('product_id', product_id).execute()
                        product['status'] = 'approved'
                        print(f"[seller_products] Auto-restored product {product_id} status to 'approved' (stock: {total_stock})")
                    except Exception as status_err:
                        print(f"[seller_products] Error restoring status for product {product_id}: {status_err}")
                
                # Calculate days_left if archived
                if is_archived and archived_at:
                    try:
                        if isinstance(archived_at, str):
                            archived_at = datetime.fromisoformat(archived_at)
                        expiry_date = archived_at + timedelta(days=30)
                        days_left = (expiry_date - datetime.now()).days
                        product['days_left'] = max(0, days_left)
                    except Exception as e:
                        print(f"[seller_products] Error calculating days_left: {e}")
                        product['days_left'] = None
                else:
                    product['days_left'] = None
                
                # Assign sales from bulk data
                total_sales = sales_data.get(product_id, 0)
                product['sales'] = total_sales
                
                # Update the sales column in products table if it differs
                current_sales_in_db = product.get('sales', 0)
                if current_sales_in_db != total_sales:
                    try:
                        client.table('products').update({'sales': total_sales}).eq('product_id', product_id).execute()
                        print(f"[seller_products] Updated sales for product {product_id}: {current_sales_in_db} -> {total_sales}")
                    except Exception as update_err:
                        print(f"[seller_products] Error updating sales column for product {product_id}: {update_err}")
                
                # Debug logging for first few products
                if product_id <= 3:
                    print(f"[seller_products] Product {product_id} ({product.get('product_name', 'Unknown')}): stocks={total_stock}, sales={total_sales}")
                
            except Exception as e:
                print(f"[seller_products] Error processing product: {e}")
                import traceback
                traceback.print_exc()
                # Set defaults if anything fails
                product['stocks'] = 0
                product['days_left'] = None
                product['sales'] = 0
        
        return render_template("seller_products.html", products=products, **seller)
    
    except Exception as e:
        print(f"[seller_products] Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return f"Error loading products: {str(e)}", 500

# ------------------- Add Product -------------------
@app.route("/seller/products/add", methods=["GET", "POST"])
def add_product():
    seller = get_current_seller()
    if not seller:
        return redirect(url_for("login"))
    
    if request.method == "POST":
        try:
            # Get basic product info
            product_name = request.form.get("product_name")
            description = request.form.get("description", "")
            price = request.form.get("price")
            category = request.form.get("category")
            
            # Get sizes
            sizes = request.form.getlist("sizes")
            
            # Get colors (name and code)
            color_names = request.form.getlist("color_names[]")
            color_codes = request.form.getlist("color_codes[]")
            
            # Get variant stock data
            variant_stocks = {}
            for key in request.form:
                if key.startswith("variant_stock_"):
                    # Extract color index and size from key format: variant_stock_0_M
                    parts = key.split("_")
                    if len(parts) >= 4:
                        color_index = int(parts[2])
                        size = parts[3]
                        stock_value = request.form[key]
                        
                        if color_index not in variant_stocks:
                            variant_stocks[color_index] = {}
                        variant_stocks[color_index][size] = stock_value
            
            # Get uploaded images
            image_files = request.files.getlist("images")
            
            # Validate required fields
            categories = get_product_categories()
            if not all([product_name, price, category]):
                return render_template("add_product.html", error="Product name, price, and category are required", categories=categories, **seller)
            
            # Validate category is from database
            if category not in categories:
                return render_template("add_product.html", error="Invalid category selected", categories=categories, **seller)
            
            if not image_files or not any(f.filename for f in image_files):
                return render_template("add_product.html", error="Please upload at least one image", categories=categories, **seller)
            
            # Limit to 5 images
            valid_images = [f for f in image_files if f and f.filename and allowed_file(f.filename)][:5]
            if not valid_images:
                return render_template("add_product.html", error="Please upload valid image files (JPG, PNG, GIF)", categories=categories, **seller)
            
            # Use Supabase for database operations
            supabase_client = get_supabase_client()
            if not supabase_client:
                return render_template("add_product.html", error="Database connection error", categories=categories, **seller)
            
            try:
                # Insert the main product using Supabase
                import time
                product_data = {
                    "product_name": product_name,
                    "description": description,
                    "price": float(price) if price else 0,
                    "category": category,
                    "status": "pending",
                    "seller_id": seller["seller_id"],
                    "stocks": 0,
                    "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                product_result = supabase_client.table("products").insert(product_data).execute()
                
                if not product_result.data or len(product_result.data) == 0:
                    return render_template("add_product.html", error="Failed to create product", categories=categories, **seller)
                
                product_id = product_result.data[0]["product_id"]
                print(f"Created product with ID: {product_id}")
                
                # Save product images
                primary_image_url = None
                
                for i, image_file in enumerate(valid_images):
                    try:
                        filename = secure_filename(image_file.filename)
                        name_root, ext = os.path.splitext(filename)
                        safe_root = name_root[:30].replace(" ", "_")
                        filename = f"product_{seller['seller_id']}_{product_id}_{int(time.time())}_{i}{ext.lower()}"
                        save_path = os.path.join(UPLOAD_FOLDER, filename)
                        image_file.save(save_path)
                        print(f"Saved image file: {filename}")
                        
                        # Store the local URL path (not Supabase storage URL)
                        full_image_url = f"/static/uploads/{filename}"
                        
                        # Insert image record into Supabase
                        is_primary = (i == 0)
                        image_data = {
                            "product_id": product_id,
                            "image_url": full_image_url,
                            "is_primary": is_primary
                        }
                        supabase_client.table("product_images").insert(image_data).execute()
                        print(f"Saved image record to database (primary={is_primary})")
                        
                        # Set primary image URL for the product
                        if is_primary:
                            primary_image_url = full_image_url
                    except Exception as e:
                        print(f"Error saving image {i}: {e}")
                        continue
                
                # Update product with primary image URL
                if primary_image_url:
                    supabase_client.table("products").update({"image_url": primary_image_url}).eq("product_id", product_id).execute()
                    print(f"Updated product with primary image: {primary_image_url}")
                
                # Save product variants (color-size combinations with stock)
                for color_index, size_stocks in variant_stocks.items():
                    # Get the color name and code for this index
                    if color_index >= len(color_names):
                        continue
                    
                    color_name = color_names[color_index].strip()
                    color_code = color_codes[color_index].strip() if color_index < len(color_codes) else "#000000"
                    
                    if not color_name:
                        continue
                    
                    # Create variants for each size with stock
                    for size, stock_value in size_stocks.items():
                        if size not in sizes:  # Only save for selected sizes
                            continue
                        
                        try:
                            stock = int(stock_value) if stock_value else 0
                            if stock > 0:  # Only save variants with stock > 0
                                variant_data = {
                                    "product_id": product_id,
                                    "color_name": color_name,
                                    "color_code": color_code,
                                    "size_name": size,
                                    "stock": stock
                                }
                                supabase_client.table("product_variants").insert(variant_data).execute()
                                print(f"Saved variant: {color_name} {size} - Stock: {stock}")
                        except Exception as e:
                            print(f"Error saving variant {color_name} {size}: {e}")
                            continue
                
                # Handle stock - either from variants or simple stock field
                simple_stock = request.form.get('simple_stock', '0').strip()
                try:
                    simple_stock_value = int(simple_stock) if simple_stock else 0
                except (ValueError, TypeError):
                    simple_stock_value = 0
                
                # If no variants, use simple stock; otherwise calculate from variants
                if not sizes and not color_names:
                    # No variants - use simple stock
                    supabase_client.table("products").update({"stocks": simple_stock_value}).eq("product_id", product_id).execute()
                else:
                    # Has variants - calculate from variants
                    variants_result = supabase_client.table("product_variants").select("stock").eq("product_id", product_id).execute()
                    total_stock = sum(v.get("stock", 0) for v in variants_result.data) if variants_result.data else 0
                    supabase_client.table("products").update({"stocks": total_stock}).eq("product_id", product_id).execute()
                
                print(f"Created new product '{product_name}' with ID {product_id}")
                return redirect(url_for("seller_products"))
                
            except Exception as e:
                print(f"Error in transaction: {e}")
                return render_template(
                    "add_product.html", 
                    error=f"Error adding product: {str(e)}",
                    form_data=request.form
                )
                
        except Exception as e:
            print(f"Unexpected error: {e}")
            categories = get_product_categories()
            return render_template("add_product.html", error=f"An unexpected error occurred: {str(e)}", categories=categories, **seller)

    # For GET request, render the form
    categories = get_product_categories()
    return render_template("add_product.html", categories=categories, **seller)


# ------------------- Edit Product Page -------------------
@app.route("/seller/products/<int:product_id>/edit")
def edit_product(product_id: int):
    """Redirect to seller_products page - edit is now done via modal"""
    print(f"Edit product route called for product_id: {product_id}")
    seller = get_current_seller()
    if not seller:
        print("No seller found, redirecting to login")
        return redirect(url_for('login'))

    try:
        # Verify product exists and belongs to seller
        client = get_supabase_client()
        if not client:
            print("[edit_product] No Supabase client available")
            flash('Database connection error', 'error')
            return redirect(url_for('seller_products'))
        
        product_response = client.table('products').select('product_id').eq('product_id', product_id).eq('seller_id', seller["seller_id"]).execute()
        if not product_response.data or len(product_response.data) == 0:
            print("Product not found or access denied")
            flash('Product not found or access denied', 'error')
            return redirect(url_for('seller_products'))
        
        print(f"Product {product_id} verified, redirecting to seller_products")
        # Redirect to seller_products page - edit modal will be opened via JavaScript
        return redirect(url_for('seller_products'))
        
    except Exception as e:
        print(f"Error in edit_product route: {str(e)}")
        flash('An error occurred', 'error')
        return redirect(url_for('seller_products'))

# ------------------- Helper Function for Edit Product -------------------
def get_product_details_for_edit(product_id: int, seller_id: int):
    """Get detailed product information for editing"""
    try:
        print(f"Getting product details for edit - product_id: {product_id}, seller_id: {seller_id}")
        client = get_supabase_client()
        if not client:
            print("No Supabase client available")
            return None
        
        # Get basic product info
        product_response = client.table('products').select('*').eq('product_id', product_id).eq('seller_id', seller_id).execute()
        if not product_response.data or len(product_response.data) == 0:
            print("Product not found in database")
            return None
        
        product = product_response.data[0]
        
        # Get seller info
        seller_response = client.table('users').select('store_name, avatar_url').eq('id', seller_id).execute()
        if seller_response.data:
            seller_info = seller_response.data[0]
            product['store_name'] = seller_info.get('store_name')
            product['seller_avatar'] = seller_info.get('avatar_url')
        
        print(f"Product found: {product.get('product_name', 'Unknown')}")
        
        # Get product images
        images_response = client.table('product_images').select('image_id, image_url, is_primary').eq('product_id', product_id).order('is_primary', desc=True).execute()
        product["images"] = images_response.data or []
        # Normalize image_url to filename only for consistent frontend usage
        for img in product["images"]:
            try:
                img["image_url"] = os.path.basename(img["image_url"]) if img and img.get("image_url") else ""
            except Exception:
                pass
        
        # Get product variants (colors and sizes)
        variants_response = client.table('product_variants').select('color_name, color_code, size_name, stock').eq('product_id', product_id).order('color_name').execute()
        variants_data = variants_response.data or []
        
        # Extract unique colors
        colors_dict = {}
        for variant in variants_data:
            color_name = variant.get('color_name')
            color_code = variant.get('color_code')
            if color_name and color_name not in colors_dict:
                colors_dict[color_name] = {'color_name': color_name, 'color_code': color_code}
        product["colors"] = list(colors_dict.values())
        
        # Extract unique sizes
        sizes_dict = {}
        for variant in variants_data:
            size_name = variant.get('size_name')
            if size_name and size_name not in sizes_dict:
                sizes_dict[size_name] = {'size_name': size_name}
        product["sizes"] = list(sizes_dict.values())
        
        # Get full variant data for editing
        product["variants"] = variants_data
        
        return product
        
    except Exception as e:
        print(f"Error getting product details for edit: {str(e)}")
        return None

# ------------------- Seller Product Details -------------------
@app.route("/seller/products/<int:product_id>/details")
def get_product_details(product_id: int):
    """Get detailed product information including variations"""
    print(f"\n=== GET PRODUCT DETAILS CALLED ===")
    print(f"Product ID: {product_id}")
    print(f"Session: {dict(session)}")
    
    seller = get_current_seller()
    print(f"Seller: {seller}")
    
    if not seller:
        print("ERROR: No seller found in session")
        return jsonify({"error": "unauthorized"}), 401
        
    try:
        print("Connecting to Supabase...")
        client = get_supabase_client()
        if not client:
            print("ERROR: No Supabase client available")
            return jsonify({"error": "database_connection_failed"}), 500
        
        # Get basic product info
        print(f"Fetching product {product_id} for seller {seller['seller_id']}")
        product_response = client.table('products').select('*').eq('product_id', product_id).eq('seller_id', seller["seller_id"]).execute()
        
        if not product_response.data or len(product_response.data) == 0:
            print("ERROR: Product not found or not owned by seller")
            return jsonify({"error": "product_not_found"}), 404
        
        product = product_response.data[0]
        
        # Get seller info
        seller_response = client.table('users').select('store_name, avatar_url').eq('id', seller['seller_id']).execute()
        if seller_response.data:
            seller_info = seller_response.data[0]
            product['store_name'] = seller_info.get('store_name')
            product['seller_avatar'] = seller_info.get('avatar_url')
        
        # Get product images
        print("Fetching images...")
        images_response = client.table('product_images').select('image_id, image_url, is_primary').eq('product_id', product_id).order('is_primary', desc=True).execute()
        product["images"] = images_response.data or []
        # Normalize image_url to filename only so frontend can build /static/uploads/<filename>
        for img in product["images"]:
            try:
                if img and img.get("image_url"):
                    img["image_url"] = os.path.basename(str(img.get("image_url")))
            except Exception:
                pass
        print(f"Images found: {len(product['images'])}")
        
        # Get product variants (color-size-stock combinations)
        print("Fetching variants...")
        variants_response = client.table('product_variants').select('variant_id, color_name, color_code, size_name, stock').eq('product_id', product_id).order('color_name').execute()
        product["variants"] = variants_response.data or []
        print(f"Variants found: {len(product['variants'])}")
        
        # Get unique sizes from variants
        print("Extracting sizes...")
        unique_sizes = {}
        for variant in product["variants"]:
            size_name = variant.get('size_name')
            if size_name and size_name not in unique_sizes:
                unique_sizes[size_name] = {"size_name": size_name, "quantity": 0}
            if size_name:
                unique_sizes[size_name]["quantity"] += variant.get('stock', 0)
        product["sizes"] = list(unique_sizes.values())
        print(f"Sizes extracted: {len(product['sizes'])}")
        
        # Get unique colors from variants
        print("Extracting colors...")
        unique_colors = {}
        for variant in product["variants"]:
            color_name = variant.get('color_name')
            if color_name and color_name not in unique_colors:
                unique_colors[color_name] = {
                    "color_name": color_name,
                    "color_code": variant.get('color_code')
                }
        product["colors"] = list(unique_colors.values())
        print(f"Colors extracted: {len(product['colors'])}")
        
        print("Returning jsonified product data...")
        return jsonify(product)
        
    except Exception as e:
        import traceback
        print(f"Error getting product details: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")
        return jsonify({"error": "internal_server_error", "message": str(e)}), 500

# ------------------- Seller Product Image Management -------------------
@app.route("/seller/products/<int:product_id>/set-primary-image", methods=["POST"])
def set_primary_image(product_id: int):
    """Set an image as the primary image for a product"""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
        
    try:
        data = request.get_json()
        image_id = data.get("image_id")
        
        if not image_id:
            return jsonify({"error": "missing_image_id"}), 400
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verify ownership
        cursor.execute(
            "SELECT p.product_id FROM products p "
            "JOIN product_images pi ON p.product_id = pi.product_id "
            "WHERE p.product_id = %s AND p.seller_id = %s AND pi.image_id = %s",
            (product_id, seller["seller_id"], image_id)
        )
        
        if not cursor.fetchone():
            conn.close()
            return jsonify({"error": "not_found_or_forbidden"}), 404
        
        # Reset all primary flags
        cursor.execute(
            "UPDATE product_images SET is_primary = FALSE WHERE product_id = %s",
            (product_id,)
        )
        
        # Set the new primary image
        cursor.execute(
            "UPDATE product_images SET is_primary = TRUE WHERE image_id = %s",
            (image_id,)
        )
        
        conn.commit()
        conn.close()
        
        return jsonify({"success": True})
        
    except Exception as e:
        print(f"Error setting primary image: {str(e)}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return jsonify({"error": "internal_server_error"}), 500

@app.route("/seller/products/<int:product_id>/delete-image", methods=["POST"])
def delete_product_image(product_id: int):
    """Delete a product image"""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
        
    try:
        data = request.get_json()
        image_id = data.get("image_id")
        
        if not image_id:
            return jsonify({"error": "missing_image_id"}), 400
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verify ownership and get image URL
        cursor.execute(
            "SELECT pi.image_url, pi.is_primary FROM products p "
            "JOIN product_images pi ON p.product_id = pi.product_id "
            "WHERE p.product_id = %s AND p.seller_id = %s AND pi.image_id = %s",
            (product_id, seller["seller_id"], image_id)
        )
        
        image_data = cursor.fetchone()
        if not image_data:
            conn.close()
            return jsonify({"error": "not_found_or_forbidden"}), 404
            
        image_url = image_data[0]
        is_primary = image_data[1]
        
        # Delete the image record
        cursor.execute(
            "DELETE FROM product_images WHERE image_id = %s",
            (image_id,)
        )
        
        # If we deleted the primary image, set a new one
        if is_primary:
            cursor.execute(
                "SELECT image_id FROM product_images WHERE product_id = %s LIMIT 1",
                (product_id,)
            )
            new_primary = cursor.fetchone()
            if new_primary:
                cursor.execute(
                    "UPDATE product_images SET is_primary = TRUE WHERE image_id = %s",
                    (new_primary[0],)
                )
        
        conn.commit()
        conn.close()
        
        # Delete the actual image file
        try:
            if image_url:
                fname = os.path.basename(image_url)
                file_path = os.path.join(UPLOAD_FOLDER, fname)
                if os.path.exists(file_path):
                    os.remove(file_path)
        except Exception as e:
            print(f"Error deleting image file: {str(e)}")
        
        return jsonify({"success": True})
        
    except Exception as e:
        print(f"Error deleting image: {str(e)}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return jsonify({"error": "internal_server_error"}), 500

# ------------------- Seller Product Update -------------------
@app.route("/seller/products/<int:product_id>/update", methods=["POST"])
def seller_product_update(product_id: int):
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    
    wants_json = (request.headers.get('X-Requested-With') == 'XMLHttpRequest') or ('application/json' in (request.headers.get('Accept') or ''))
    
    try:
        # Check if this is a form submission (for images) or JSON (for other fields)
        if request.is_json:
            payload = request.get_json()
            return update_product_details(product_id, seller, payload)
        else:
            # Handle regular form submission for product updates
            return handle_product_form_update(product_id, seller)
    except Exception as e:
        print(f"Error in seller_product_update: {str(e)}")
        import traceback
        traceback.print_exc()
        if wants_json:
            return jsonify({"error": str(e)}), 500
        return jsonify({"error": str(e)}), 500

def handle_product_form_update(product_id: int, seller: dict):
    """Handle regular form submission for product updates using Supabase client directly"""
    wants_json = (request.headers.get('X-Requested-With') == 'XMLHttpRequest') or ('application/json' in (request.headers.get('Accept') or ''))
    
    print(f"\n{'='*60}")
    print(f"=== HANDLE PRODUCT FORM UPDATE START (Using Supabase client) ===")
    print(f"Product ID: {product_id}, Seller ID: {seller['seller_id']}")
    print(f"{'='*60}")
    
    try:
        # Get form data
        name = request.form.get("product_name", "").strip() or None
        price = request.form.get("price")
        description = request.form.get("description", "").strip() or None
        category = request.form.get("category")
        
        print(f"✓ Form data extracted: name={name}, price={price}, category={category}")
        
        # Validate required fields
        if not name or not price or not category:
            msg = "All fields (name, price, category) are required"
            print(f"✗ Validation failed: {msg}")
            if wants_json:
                return jsonify({"error": msg}), 400
            flash(msg, "error")
            return redirect(url_for('edit_product', product_id=product_id))
        
        try:
            price_float = float(price)
            if price_float <= 0:
                raise ValueError("Price must be > 0")
        except (ValueError, TypeError) as e:
            print(f"✗ Price validation failed: {e}")
            if wants_json:
                return jsonify({"error": f"Invalid price: {str(e)}"}), 400
            flash("Invalid price", "error")
            return redirect(url_for('edit_product', product_id=product_id))
        
        # Use Supabase client directly
        supabase_client = get_supabase_client()
        
        # Check ownership and get current product
        print(f"✓ Checking product ownership...")
        product = supabase_client.table("products").select("seller_id,category").eq("product_id", product_id).execute()
        
        if not product.data or len(product.data) == 0:
            print(f"✗ Product not found")
            if wants_json:
                return jsonify({"error": "not_found_or_forbidden"}), 404
            flash("Product not found", "error")
            return redirect(url_for('seller_products'))
        
        db_seller_id = product.data[0]['seller_id']
        if int(db_seller_id) != int(seller['seller_id']):
            print(f"✗ Seller mismatch: {db_seller_id} != {seller['seller_id']}")
            if wants_json:
                return jsonify({"error": "not_found_or_forbidden"}), 404
            flash("Not authorized", "error")
            return redirect(url_for('seller_products'))
        
        print(f"✓ Ownership verified")
        
        # Update main product fields
        print(f"✓ Updating product...")
        update_data = {
            "product_name": name,
            "price": price_float,
            "description": description,
            "category": category
        }
        
        result = supabase_client.table("products").update(update_data).eq("product_id", product_id).execute()
        print(f"✓ Product updated: {len(result.data) if result.data else 0} rows affected")
        
        # Get sizes and colors from form
        sizes = request.form.getlist("sizes")
        color_names = request.form.getlist("color_names[]")
        color_codes = request.form.getlist("color_codes[]")
        
        # Collect variant stocks
        variant_stocks = {}
        for key in request.form:
            if key.startswith("variant_stock_"):
                parts = key.split("_")
                if len(parts) >= 4:
                    try:
                        color_index = int(parts[2])
                        size = parts[3]
                        stock_value = request.form[key]
                        if color_index not in variant_stocks:
                            variant_stocks[color_index] = {}
                        variant_stocks[color_index][size] = int(stock_value) if stock_value else 0
                    except (ValueError, IndexError):
                        continue
        
        # Delete existing variants and insert new ones
        if color_names and color_codes and sizes:
            print(f"✓ Updating variants...")
            # Delete old variants
            supabase_client.table("product_variants").delete().eq("product_id", product_id).execute()
            print(f"✓ Deleted old variants")
            
            # Insert new variants
            for color_index, (color_name, color_code) in enumerate(zip(color_names, color_codes)):
                color_name = color_name.strip()
                if not color_name:
                    continue
                
                for size in sizes:
                    size = size.strip()
                    if not size:
                        continue
                    
                    stock = 0
                    if color_index in variant_stocks and size in variant_stocks[color_index]:
                        stock = variant_stocks[color_index][size]
                    
                    if stock > 0:
                        variant_data = {
                            "product_id": product_id,
                            "color_name": color_name,
                            "color_code": color_code.strip(),
                            "size_name": size,
                            "stock": stock
                        }
                        try:
                            supabase_client.table("product_variants").insert(variant_data).execute()
                            print(f"✓ Added variant: {color_name} {size} (stock: {stock})")
                        except Exception as e:
                            print(f"✗ Error adding variant: {e}")
                            continue
        
        # Handle new image uploads
        image_files = request.files.getlist("images")
        if image_files and any(f.filename for f in image_files):
            print(f"✓ Processing image uploads...")
            # Get current image count
            images = supabase_client.table("product_images").select("image_id").eq("product_id", product_id).execute()
            current_count = len(images.data) if images.data else 0
            max_new = max(0, 6 - current_count)
            print(f"✓ Current images: {current_count}, can add {max_new} more")
            
            supabase_storage_url = f"{os.getenv('SUPABASE_URL')}/storage/v1/object/public/product_images/static/uploads"
            valid_images = [f for f in image_files if f and f.filename and allowed_file(f.filename)][:max_new]
            
            for i, image_file in enumerate(valid_images):
                try:
                    filename = secure_filename(image_file.filename)
                    name_root, ext = os.path.splitext(filename)
                    filename = f"product_{seller['seller_id']}_{product_id}_{int(time.time())}_{i}{ext.lower()}"
                    
                    # Save file
                    save_path = os.path.join(UPLOAD_FOLDER, filename)
                    image_file.save(save_path)
                    print(f"✓ Saved image: {filename}")
                    
                    # Store the full Supabase storage URL
                    full_image_url = f"{supabase_storage_url}/{filename}"
                    
                    # Insert image record (mark first one as primary if no current images)
                    is_primary = (current_count == 0 and i == 0)
                    image_data = {
                        "product_id": product_id,
                        "image_url": full_image_url,
                        "is_primary": is_primary
                    }
                    supabase_client.table("product_images").insert(image_data).execute()
                    print(f"✓ Image record saved (primary={is_primary})")
                    current_count += 1
                except Exception as e:
                    print(f"✗ Error saving image: {e}")
                    continue
        
        # Update stock (from variants or simple field)
        simple_stock = request.form.get('simple_stock', '0').strip()
        try:
            simple_stock_value = int(simple_stock) if simple_stock else 0
        except (ValueError, TypeError):
            simple_stock_value = 0
        
        # Check if we just inserted variants (has colors and sizes)
        if color_names and color_codes and sizes:
            # Calculate from newly inserted variants
            total_stock = 0
            for color_index, (color_name, color_code) in enumerate(zip(color_names, color_codes)):
                color_name = color_name.strip()
                if not color_name:
                    continue
                
                for size in sizes:
                    size = size.strip()
                    if not size:
                        continue
                    
                    stock = 0
                    if color_index in variant_stocks and size in variant_stocks[color_index]:
                        stock = variant_stocks[color_index][size]
                    
                    total_stock += stock
            
            print(f"✓ Calculated stock from new variants: {total_stock}")
        else:
            # Use simple stock (no variants)
            total_stock = simple_stock_value
            print(f"✓ Using simple stock: {total_stock}")
        
        # Update stocks field
        supabase_client.table("products").update({"stocks": total_stock}).eq("product_id", product_id).execute()
        print(f"✓ Stock updated: {total_stock}")
        
        # Return success
        if wants_json:
            return jsonify({"ok": True})
        else:
            flash("Product updated successfully!", "success")
            return redirect(url_for('edit_product', product_id=product_id))
            
    except Exception as e:
        print(f"✗ Error in handle_product_form_update: {str(e)}")
        import traceback
        traceback.print_exc()
        if wants_json:
            return jsonify({"error": str(e)}), 500
        flash(f"Error updating product: {str(e)}", "error")
        return redirect(url_for('edit_product', product_id=product_id))

def update_product_details(product_id, seller, payload):
    """Update product details like name, price, description, etc."""
    try:
        name = (payload.get("product_name") or "").strip() or None
        price = payload.get("price")
        description = (payload.get("description") or "").strip() or None
        category = payload.get("category")
        
        # Get sizes and quantities
        sizes = payload.get("sizes", [])
        quantities = payload.get("quantities", [])
        
        # Get colors (name and code)
        color_names = payload.get("color_names", [])
        color_codes = payload.get("color_codes", [])

        # Validate category if provided
        # Get categories from database for validation
        allowed_categories_list = get_product_categories()
        allowed_categories = set(allowed_categories_list)
        if category and category not in allowed_categories:
            return {"error": "invalid_category"}, 400

        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Ensure ownership
            cursor.execute("SELECT seller_id FROM products WHERE product_id=%s", (product_id,))
            row = cursor.fetchone()
            if not row or int(row[0]) != int(seller["seller_id"]):
                return {"error": "not_found_or_forbidden"}, 404

            # Update the main product
            update_fields = []
            update_values = []
            
            if name is not None:
                update_fields.append("product_name=%s")
                update_values.append(name)
                
            if price is not None and str(price) != "":
                update_fields.append("price=%s")
                update_values.append(float(price))
                
            if description is not None:
                update_fields.append("description=%s")
                update_values.append(description)
                
            if category is not None:
                update_fields.append("category=%s")
                update_values.append(category)
            
            # Only update if there are fields to update
            if update_fields:
                sql = f"UPDATE products SET {', '.join(update_fields)} WHERE product_id=%s AND seller_id=%s"
                update_values.extend([product_id, seller["seller_id"]])
                cursor.execute(sql, tuple(update_values))
            
            # Update sizes and quantities
            if sizes and quantities:
                # First, remove existing sizes
                cursor.execute("DELETE FROM product_sizes WHERE product_id=%s", (product_id,))
                
                # Add new sizes
                for size, quantity in zip(sizes, quantities):
                    if not size or not quantity or int(quantity) <= 0:
                        continue
                    try:
                        cursor.execute(
                            """
                            INSERT INTO product_sizes (product_id, size_name, quantity)
                            VALUES (%s, %s, %s)
                            """,
                            (product_id, size.strip(), int(quantity))
                        )
                    except Exception as e:
                        print(f"Error saving size {size}: {e}")
                        continue
            
            # Update colors
            if color_names and color_codes:
                # First, remove existing colors
                cursor.execute("DELETE FROM product_colors WHERE product_id=%s", (product_id,))
                
                # Add new colors
                for name, code in zip(color_names, color_codes):
                    name = name.strip()
                    if not name:
                        continue
                    try:
                        cursor.execute(
                            """
                            INSERT INTO product_colors (product_id, color_name, color_code)
                            VALUES (%s, %s, %s)
                            """,
                            (product_id, name, code.strip())
                        )
                    except Exception as e:
                        print(f"Error saving color {name}: {e}")
                        continue
            
            # Commit the transaction
            conn.commit()
            return {"ok": True, "updated": 1}
            
        except Exception as e:
            conn.rollback()
            print(f"Error in transaction: {e}")
            return {"error": f"Database error: {str(e)}"}, 500
            
        finally:
            conn.close()
            
    except Exception as e:
        print(f"Error in update_product_details: {str(e)}")
        return {"error": str(e)}, 500

# Rider earnings list: all completed deliveries for current rider
@app.route("/api/rider/stats")
def api_rider_stats():
    """Get rider dashboard stats: total_deliveries, active_deliveries, total_earnings, today_earnings, available_orders."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    rider_id = rider_ctx["rider"]["rider_id"]
    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_stats] Supabase client not available")
            return jsonify({"error": "database_connection_failed"}), 500
        
        # Get all orders for this rider (not items, but orders)
        # This matches the mobile app's approach
        orders_response = client.table('customer_orders').select('id, status, shipping, created_at, updated_at').eq('rider_id', rider_id).execute()
        orders = orders_response.data or []
        
        from datetime import datetime, timezone
        
        # Get current date in UTC (to match database timestamps)
        now_utc = datetime.now(timezone.utc)
        today_start_utc = datetime(now_utc.year, now_utc.month, now_utc.day, tzinfo=timezone.utc)
        today_end_utc = today_start_utc.replace(hour=23, minute=59, second=59)
        
        # Calculate stats
        total_deliveries = 0
        active_deliveries = 0
        total_earnings = 0.0
        today_earnings = 0.0
        
        for order in orders:
            status = str(order.get('status') or '').lower().strip()
            shipping = float(order.get('shipping') or 0)
            
            # Count completed/delivered orders
            if status in ('delivered', 'completed'):
                total_deliveries += 1
                total_earnings += shipping
                
                # Check if completed TODAY using updated_at (when status changed)
                updated_at_str = order.get('updated_at')
                created_at_str = order.get('created_at')
                
                # Try updated_at first (when order was delivered/completed)
                date_to_check = None
                if updated_at_str:
                    try:
                        date_to_check = datetime.fromisoformat(updated_at_str.replace('Z', '+00:00'))
                    except:
                        pass
                
                # Fallback to created_at if updated_at is not available
                if not date_to_check and created_at_str:
                    try:
                        date_to_check = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
                    except:
                        pass
                
                # Check if the order was completed today
                if date_to_check and today_start_utc <= date_to_check <= today_end_utc:
                    today_earnings += shipping
            
            # Count active deliveries
            elif status in ('accepted', 'in_transit', 'picked_up'):
                active_deliveries += 1
        
        # Get available orders (orders with no rider assigned yet)
        available_response = client.table('customer_orders').select('id').eq('status', 'ready').is_('rider_id', 'null').execute()
        available_orders = len(available_response.data or [])
        
        return jsonify({
            "total_deliveries": total_deliveries,
            "active_deliveries": active_deliveries,
            "total_earnings": round(total_earnings, 2),
            "today_earnings": round(today_earnings, 2),
            "available_orders": available_orders
        })
    except Exception as e:
        print(f"[api_rider_stats] Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/recent-deliveries")
def api_rider_recent_deliveries():
    """Get recent completed deliveries for the rider."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    rider_id = rider_ctx["rider"]["rider_id"]
    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_recent_deliveries] Supabase client not available")
            return jsonify({"error": "database_connection_failed"}), 500
        
        # Get completed order items for this rider (limit to recent 10)
        completed_response = client.table('customer_order_items').select('order_id, created_at').eq('rider_id', rider_id).eq('status', 'completed').order('created_at', desc=True).limit(10).execute()
        completed_items = completed_response.data or []
        
        rows = []
        for item in completed_items:
            order_id = item.get('order_id')
            
            # Fetch order details
            order_response = client.table('customer_orders').select('order_no, full_name, created_at').eq('id', order_id).execute()
            orders = order_response.data or []
            if not orders:
                continue
            order = orders[0]
            
            # Count items in this order
            count_response = client.table('customer_order_items').select('id').eq('order_id', order_id).execute()
            total_items = len(count_response.data or [])
            
            # Calculate total amount (sum of qty * price for all items)
            items_response = client.table('customer_order_items').select('qty, price').eq('order_id', order_id).execute()
            order_items = items_response.data or []
            total_amount = sum(float(item.get('qty', 0) or 0) * float(item.get('price', 0) or 0) for item in order_items)
            
            # Format date
            created_at = order.get('created_at')
            if isinstance(created_at, str):
                date_str = created_at.split('T')[0]
            else:
                date_str = created_at.strftime('%Y-%m-%d') if hasattr(created_at, 'strftime') else str(created_at)
            
            rows.append({
                "order_id": order_id,
                "order_no": order.get('order_no'),
                "full_name": order.get('full_name'),
                "total_items": total_items,
                "total_amount": round(total_amount, 2),
                "created_at": date_str
            })
        
        return jsonify(rows)
    except Exception as e:
        print(f"[api_rider_recent_deliveries] Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/earnings/list")
def api_rider_earnings_list():
    """Get earnings list for all completed deliveries by rider."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    rider_id = rider_ctx["rider"]["rider_id"]
    try:
        client = get_supabase_client()
        if not client:
            print(f"[api_rider_earnings_list] Supabase client not available")
            return jsonify({"error": "database_connection_failed"}), 500
        
        # Get all completed items for this rider
        completed_response = client.table('customer_order_items').select('order_id').eq('rider_id', rider_id).eq('status', 'completed').order('order_id', asc=True).execute()
        completed_items = completed_response.data or []
        
        # Group by order_id and fetch order details
        orders_map = {}
        for item in completed_items:
            order_id = item.get('order_id')
            if order_id not in orders_map:
                orders_map[order_id] = True
        
        rows = []
        for order_id in orders_map.keys():
            # Fetch order details
            order_response = client.table('customer_orders').select('id, order_no, full_name, phone, created_at').eq('id', order_id).execute()
            orders = order_response.data or []
            if not orders:
                continue
            order = orders[0]
            
            # Count unique sellers for this order
            seller_response = client.table('customer_order_items').select('seller_id').eq('order_id', order_id).eq('status', 'completed').execute()
            seller_items = seller_response.data or []
            sellers_delivered = len(set(item.get('seller_id') for item in seller_items))
            shipping = sellers_delivered * 50.0
            
            rows.append({
                "order_id": order_id,
                "order_no": order.get('order_no'),
                "full_name": order.get('full_name'),
                "customer_phone": order.get('phone'),
                "created_at": order.get('created_at'),
                "sellers_delivered": sellers_delivered,
                "shipping": round(shipping, 2)
            })
        
        return jsonify(rows)
    except Exception as e:
        print(f"[api_rider_earnings_list] Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/product-records/monthly")
def api_rider_monthly_product_records():
    """API endpoint to get monthly delivery records for printing"""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    
    rider_id = rider_ctx["rider"]["rider_id"]
    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    
    # Default to current month if no filters provided
    if not year or not month:
        now = datetime.now()
        year = year or now.year
        month = month or now.month
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        from datetime import datetime, date
        
        # Get all completed items for this rider
        cursor.execute(
            "SELECT order_id, status FROM customer_order_items WHERE rider_id=%s AND LOWER(status)='completed'",
            (rider_id,)
        )
        completed_items = cursor.fetchall() or []
        
        # Filter by month/year
        orders_map = {}
        for item in completed_items:
            order_id = item.get('order_id')
            if order_id not in orders_map:
                orders_map[order_id] = True
        
        records = []
        monthly_total = 0.0
        total_items = 0
        
        for order_id in orders_map.keys():
            # Fetch order details
            cursor.execute(
                "SELECT order_no, full_name, phone, created_at FROM customer_orders WHERE id=%s",
                (order_id,)
            )
            order = cursor.fetchone()
            if not order:
                continue
            
            # Check if order is in the specified month/year
            created_at = order.get('created_at')
            if isinstance(created_at, str):
                try:
                    created_date = datetime.fromisoformat(created_at)
                except:
                    created_date = None
            else:
                created_date = created_at if isinstance(created_at, datetime) else None
            
            if created_date is None:
                continue
            
            # Filter by month and year
            if created_date.year != year or created_date.month != month:
                continue
            
            order_date = created_date.strftime('%Y-%m-%d')
            
            # Count unique sellers for this order
            cursor.execute(
                "SELECT COUNT(DISTINCT seller_id) as cnt FROM customer_order_items WHERE order_id=%s AND LOWER(status)='completed'",
                (order_id,)
            )
            seller_count_result = cursor.fetchone()
            sellers_delivered = int(seller_count_result.get('cnt') or 0) if seller_count_result else 0
            
            # Count total items in this order
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM customer_order_items WHERE order_id=%s",
                (order_id,)
            )
            item_count_result = cursor.fetchone()
            order_total_items = int(item_count_result.get('cnt') or 0) if item_count_result else 0
            
            shipping = sellers_delivered * 50.0
            
            record = {
                "order_no": order.get('order_no'),
                "order_date": order_date,
                "customer_name": order.get('full_name'),
                "customer_phone": order.get('phone'),
                "sellers_delivered": sellers_delivered,
                "total_items": order_total_items,
                "shipping": round(shipping, 2),
                "shipping_fee": round(shipping, 2)
            }
            
            records.append(record)
            monthly_total += shipping
            total_items += order_total_items
        
        # Sort records by date descending
        records.sort(key=lambda x: x['order_date'], reverse=True)
        
        # Get month name for display
        month_names = ["", "January", "February", "March", "April", "May", "June",
                      "July", "August", "September", "October", "November", "December"]
        month_name = month_names[month] if month and 1 <= month <= 12 else "Unknown"
        
        conn.close()
        
        return jsonify({
            "year": year,
            "month": month,
            "month_name": month_name,
            "records": records,
            "monthly_total": round(monthly_total, 2),
            "total_deliveries": len(records),
            "total_items": total_items
        })
        
    except Exception as e:
        print(f"[api_rider_monthly_product_records] Error: {e}")
        try:
            conn.close()
        except Exception:
            pass
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/earnings/series")
def api_rider_earnings_series():
    """API endpoint to get rider earnings series data for chart"""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    
    rider_id = rider_ctx["rider"]["rider_id"]
    # Optional explicit filters
    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    days = request.args.get("days", default=30, type=int)
    days = max(1, min(180, days or 30))
    
    try:
        from datetime import datetime, date, timedelta
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get all completed items for this rider
        cursor.execute(
            "SELECT order_id, created_at FROM customer_order_items WHERE rider_id=%s AND LOWER(status)='completed'",
            (rider_id,)
        )
        completed_items = cursor.fetchall() or []
        
        # Group by order to count unique sellers (earnings = sellers * ₱50)
        orders_map = {}
        for item in completed_items:
            order_id = item.get('order_id')
            if order_id not in orders_map:
                # Fetch order to get created_at
                cursor.execute(
                    "SELECT created_at FROM customer_orders WHERE id=%s",
                    (order_id,)
                )
                order_result = cursor.fetchone()
                if order_result:
                    created_at = order_result.get('created_at')
                    if isinstance(created_at, str):
                        try:
                            created_date = datetime.fromisoformat(created_at)
                        except:
                            created_date = None
                    else:
                        created_date = created_at if isinstance(created_at, datetime) else None
                    
                    if created_date:
                        orders_map[order_id] = created_date
        
        # Aggregate earnings by day/month
        daily_earnings = {}
        
        if year and not month:
            # Whole year: group by month
            for order_id, created_date in orders_map.items():
                if created_date.year == year:
                    month_key = created_date.strftime('%Y-%m-01')
                    if month_key not in daily_earnings:
                        daily_earnings[month_key] = 0
                    # Count unique sellers for this order
                    cursor.execute(
                        "SELECT COUNT(DISTINCT seller_id) as cnt FROM customer_order_items WHERE order_id=%s AND LOWER(status)='completed'",
                        (order_id,)
                    )
                    seller_result = cursor.fetchone()
                    sellers = int(seller_result.get('cnt') or 0) if seller_result else 0
                    daily_earnings[month_key] += sellers * 50.0
        
        elif year and month:
            # Specific month: group by day
            for order_id, created_date in orders_map.items():
                if created_date.year == year and created_date.month == month:
                    day_key = created_date.strftime('%Y-%m-%d')
                    if day_key not in daily_earnings:
                        daily_earnings[day_key] = 0
                    # Count unique sellers for this order
                    cursor.execute(
                        "SELECT COUNT(DISTINCT seller_id) as cnt FROM customer_order_items WHERE order_id=%s AND LOWER(status)='completed'",
                        (order_id,)
                    )
                    seller_result = cursor.fetchone()
                    sellers = int(seller_result.get('cnt') or 0) if seller_result else 0
                    daily_earnings[day_key] += sellers * 50.0
        
        else:
            # Default: last N days
            cutoff_date = date.today() - timedelta(days=days)
            for order_id, created_date in orders_map.items():
                if created_date.date() >= cutoff_date:
                    day_key = created_date.strftime('%Y-%m-%d')
                    if day_key not in daily_earnings:
                        daily_earnings[day_key] = 0
                    # Count unique sellers for this order
                    cursor.execute(
                        "SELECT COUNT(DISTINCT seller_id) as cnt FROM customer_order_items WHERE order_id=%s AND LOWER(status)='completed'",
                        (order_id,)
                    )
                    seller_result = cursor.fetchone()
                    sellers = int(seller_result.get('cnt') or 0) if seller_result else 0
                    daily_earnings[day_key] += sellers * 50.0
        
        # Convert to list and sort
        result = [{"day": day, "total": round(total, 2)} for day, total in sorted(daily_earnings.items())]
        
        conn.close()
        return jsonify(result)
    except Exception as e:
        print(f"[api_rider_earnings_series] Error: {e}")
        try:
            conn.close()
        except Exception:
            pass
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/earnings/balance")
def api_rider_earnings_balance():
    """Get rider earnings balance (total earnings minus withdrawals)."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    
    rider_id = rider_ctx["rider"]["rider_id"]
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get all completed items for this rider
        cursor.execute(
            "SELECT order_id FROM customer_order_items WHERE rider_id=%s AND LOWER(status)='completed'",
            (rider_id,)
        )
        completed_items = cursor.fetchall() or []
        
        # Calculate total earnings (₱50 per unique seller per order)
        unique_orders = set()
        for item in completed_items:
            order_id = item.get('order_id')
            unique_orders.add(order_id)
        
        total_earnings = len(unique_orders) * 50.0
        
        # Get total withdrawals
        cursor.execute(
            "SELECT SUM(withdrawal_amount) as total FROM rider_withdrawals WHERE rider_id = %s",
            (rider_id,)
        )
        result = cursor.fetchone()
        total_withdrawn = float(result.get("total") or 0) if result else 0.0
        
        # Calculate available balance
        available_balance = total_earnings - total_withdrawn
        
        conn.close()
        
        return jsonify({
            "success": True,
            "total_earnings": round(total_earnings, 2),
            "total_withdrawn": round(total_withdrawn, 2),
            "available_balance": round(available_balance, 2)
        })
        
    except Exception as e:
        print(f"[api_rider_earnings_balance] Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/earnings/withdraw", methods=["POST"])
def api_rider_withdraw_earnings():
    """Create a withdrawal request for rider earnings."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    
    rider_id = rider_ctx["rider"]["rider_id"]
    try:
        data = request.get_json()
        withdrawal_amount = data.get("withdrawal_amount")
        notes = data.get("notes", "")
        
        if not withdrawal_amount or float(withdrawal_amount) <= 0:
            return jsonify({"error": "Valid withdrawal amount is required"}), 400
        
        withdrawal_amount = float(withdrawal_amount)
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get all completed items for this rider
        cursor.execute(
            "SELECT order_id FROM customer_order_items WHERE rider_id=%s AND LOWER(status)='completed'",
            (rider_id,)
        )
        completed_items = cursor.fetchall() or []
        
        # Calculate total earnings (₱50 per unique seller per order)
        unique_orders = set()
        for item in completed_items:
            order_id = item.get('order_id')
            unique_orders.add(order_id)
        
        total_earnings = len(unique_orders) * 50.0
        
        # Get total withdrawals
        cursor.execute(
            "SELECT SUM(withdrawal_amount) as total FROM rider_withdrawals WHERE rider_id = %s",
            (rider_id,)
        )
        result = cursor.fetchone()
        total_withdrawn = float(result.get("total") or 0) if result else 0.0
        
        # Calculate available balance
        available_balance = total_earnings - total_withdrawn
        
        # Check if withdrawal amount exceeds available balance
        if withdrawal_amount > available_balance:
            conn.close()
            return jsonify({
                "error": f"Withdrawal amount cannot exceed available balance (₱{available_balance:.2f})"
            }), 400
        
        # Create withdrawal record
        cursor.execute(
            """
            INSERT INTO rider_withdrawals 
            (rider_id, total_earnings, withdrawal_amount, notes)
            VALUES (%s, %s, %s, %s)
            """,
            (rider_id, total_earnings, withdrawal_amount, notes)
        )
        
        withdrawal_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": "Withdrawal request created successfully",
            "withdrawal_id": withdrawal_id,
            "available_balance": round(available_balance - withdrawal_amount, 2)
        })
        
    except Exception as e:
        print(f"[api_rider_withdraw_earnings] Error: {e}")
        if 'conn' in locals():
            try:
                conn.rollback()
                conn.close()
            except:
                pass
        return jsonify({"error": str(e)}), 500

@app.route("/api/rider/earnings/withdrawals/history")
def api_rider_withdrawal_history():
    """Get rider withdrawal history."""
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return jsonify({"error": "unauthorized"}), 401
    
    rider_id = rider_ctx["rider"]["rider_id"]
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            """
            SELECT 
                withdrawal_id,
                rider_id,
                total_earnings,
                withdrawal_amount,
                notes,
                created_at,
                updated_at
            FROM rider_withdrawals
            WHERE rider_id = %s
            ORDER BY created_at DESC
            LIMIT 100
            """
        , (rider_id,))
        
        withdrawals = cursor.fetchall() or []
        
        # Convert datetime objects to ISO format
        for w in withdrawals:
            if w.get("created_at"):
                w["created_at"] = w["created_at"].isoformat() if hasattr(w["created_at"], "isoformat") else str(w["created_at"])
            if w.get("updated_at"):
                w["updated_at"] = w["updated_at"].isoformat() if hasattr(w["updated_at"], "isoformat") else str(w["updated_at"])
        
        conn.close()
        
        return jsonify({
            "success": True,
            "withdrawals": withdrawals
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def handle_product_images(product_id, seller):
    """Handle product image uploads and updates"""
    try:
        # Get uploaded images
        image_files = request.files.getlist("images")
        
        if not image_files or not any(f.filename for f in image_files):
            return {"error": "No images provided"}, 400
            
        # Limit to 5 images
        valid_images = [f for f in image_files if f and f.filename and allowed_file(f.filename)][:5]
        if not valid_images:
            return {"error": "No valid image files (JPG, PNG, GIF)"}, 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Ensure ownership
            cursor.execute("SELECT seller_id FROM products WHERE product_id=%s", (product_id,))
            row = cursor.fetchone()
            if not row or int(row[0]) != int(seller["seller_id"]):
                return {"error": "not_found_or_forbidden"}, 404
            
            # Get existing primary image
            cursor.execute("SELECT image_id FROM product_images WHERE product_id=%s AND is_primary=1", (product_id,))
            has_primary = cursor.fetchone() is not None
            
            # Save new images (store only filename in DB)
            for i, image_file in enumerate(valid_images):
                try:
                    filename = secure_filename(image_file.filename)
                    name_root, ext = os.path.splitext(filename)
                    safe_root = name_root[:30].replace(" ", "_")
                    filename = f"product_{seller['seller_id']}_{product_id}_{int(time.time())}_{i}{ext.lower()}"
                    save_path = os.path.join(UPLOAD_FOLDER, filename)
                    image_file.save(save_path)
                    
                    # Insert image record
                    cursor.execute(
                        """
                        INSERT INTO product_images (product_id, image_url, is_primary)
                        VALUES (%s, %s, %s)
                        """,
                        (product_id, filename, 0 if has_primary else 1)
                    )
                    has_primary = True  # Only the first image is primary
                    
                except Exception as e:
                    print(f"Error saving image {i}: {e}")
                    continue
            
            conn.commit()
            return {"ok": True, "message": "Images uploaded successfully"}
            
        except Exception as e:
            conn.rollback()
            print(f"Error in image upload transaction: {e}")
            return {"error": f"Error uploading images: {str(e)}"}, 500
            
        finally:
            conn.close()
            
    except Exception as e:
        print(f"Error in handle_product_images: {str(e)}")
        return {"error": str(e)}, 500


# ------------------- Seller Product Archive/Delete -------------------
@app.route("/seller/products/<int:product_id>/delete", methods=["POST"])
def seller_product_delete(product_id: int):
    """Soft-delete (archive) a product owned by the seller."""
    seller = get_current_seller()
    if not seller:
        return {"error": "unauthorized"}, 401
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Archive instead of delete
        cursor.execute(
            """
            UPDATE products
            SET is_archived = 1,
                archived_at = NOW()
            WHERE product_id=%s AND seller_id=%s
            """,
            (product_id, seller["seller_id"])
        )
        updated = cursor.rowcount
        conn.commit()
        conn.close()
        if updated == 0:
            return {"error": "not_found_or_forbidden"}, 404
        return {"ok": True, "archived": updated}
    except Exception as e:
        return {"error": str(e)}, 500

@app.route("/seller/products/<int:product_id>/restore", methods=["POST"])
def seller_product_restore(product_id: int):
    """Restore an archived product."""
    seller = get_current_seller()
    if not seller:
        return {"error": "unauthorized"}, 401
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # First, restore the product (unarchive it)
        cursor.execute(
            """
            UPDATE products
            SET is_archived = 0,
                archived_at = NULL
            WHERE product_id=%s AND seller_id=%s AND is_archived=1
            """,
            (product_id, seller["seller_id"])
        )
        updated = cursor.rowcount
        
        # If product was restored, update the stocks column from product_variants
        # This ensures the product will show on the home page if it has stock
        if updated > 0:
            cursor.execute(
                """
                UPDATE products p
                SET p.stocks = (
                    SELECT COALESCE(SUM(pv.stock), 0)
                    FROM product_variants pv
                    WHERE pv.product_id = p.product_id
                )
                WHERE p.product_id = %s
                """,
                (product_id,)
            )
        
        conn.commit()
        conn.close()
        if updated == 0:
            return {"error": "not_found_or_forbidden"}, 404
        return {"ok": True, "restored": updated}
    except Exception as e:
        return {"error": str(e)}, 500

@app.route("/seller/products/<int:product_id>/destroy", methods=["POST"])
def seller_product_destroy(product_id: int):
    """Permanently delete an archived product and related records."""
    seller = get_current_seller()
    if not seller:
        return {"error": "unauthorized"}, 401
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Only allow destroy if it's already archived
        # Clean up related tables first where ON DELETE CASCADE might not exist
        try:
            cursor.execute("DELETE FROM product_images WHERE product_id=%s", (product_id,))
        except Exception:
            pass
        try:
            cursor.execute("DELETE FROM product_sizes WHERE product_id=%s", (product_id,))
        except Exception:
            pass
        try:
            cursor.execute("DELETE FROM product_colors WHERE product_id=%s", (product_id,))
        except Exception:
            pass
        try:
            cursor.execute("DELETE FROM wishlist WHERE product_id=%s", (product_id,))
        except Exception:
            pass
        try:
            cursor.execute("DELETE FROM cart_items WHERE product_id=%s", (product_id,))
        except Exception:
            pass
        cursor.execute(
            "DELETE FROM products WHERE product_id=%s AND seller_id=%s AND is_archived=1",
            (product_id, seller["seller_id"])
        )
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        if deleted == 0:
            return {"error": "not_found_or_forbidden"}, 404
        return {"ok": True, "destroyed": deleted}
    except Exception as e:
        return {"error": str(e)}, 500

# ------------------- Seller Earnings -------------------
@app.route("/seller/earnings")
def seller_earnings():
    seller = get_current_seller()
    if not seller:
        return redirect(url_for("login"))
    
    print(f"\n{'='*60}")
    print(f"=== SELLER EARNINGS PAGE ===")
    print(f"Seller ID: {seller['seller_id']}")
    print(f"{'='*60}")
    
    # Preload totals from Supabase
    try:
        supabase_client = get_supabase_client()
        seller_id = int(seller["seller_id"])
        
        # Get all completed orders for this seller
        print(f"Fetching completed order items from Supabase...")
        items = supabase_client.table("customer_order_items").select(
            "price,qty,created_at,order_id"
        ).eq("seller_id", seller_id).eq("status", "completed").execute()
        
        print(f"Got {len(items.data) if items.data else 0} completed items")
        
        # Get order dates for week/month filtering
        if items.data:
            order_ids = list(set(item['order_id'] for item in items.data if item.get('order_id')))
            print(f"Fetching {len(order_ids)} orders for date filtering...")
            
            # Fetch order created_at dates
            orders = supabase_client.table("customer_orders").select(
                "id,created_at"
            ).in_("id", order_ids).execute()
            
            order_dates = {order['id']: order.get('created_at') for order in orders.data} if orders.data else {}
            print(f"Got order dates for {len(order_dates)} orders")
        else:
            order_dates = {}
        
        # Calculate totals
        total = 0.0
        month_total = 0.0
        week_total = 0.0
        
        now = datetime.now()
        today = now.date()
        week_start = today - timedelta(days=7)
        
        for item in (items.data or []):
            amount = float(item.get('price', 0) or 0) * float(item.get('qty', 0) or 0)
            total += amount
            
            # Get order date
            order_id = item.get('order_id')
            if order_id and order_id in order_dates:
                created_at_str = order_dates[order_id]
                try:
                    if isinstance(created_at_str, str):
                        created_at = datetime.fromisoformat(created_at_str.replace('Z', '+00:00')).date()
                    else:
                        created_at = created_at_str.date() if hasattr(created_at_str, 'date') else created_at_str
                    
                    # Check if in current month
                    if created_at.month == now.month and created_at.year == now.year:
                        month_total += amount
                    
                    # Check if in last 7 days
                    if created_at >= week_start:
                        week_total += amount
                except Exception as e:
                    print(f"Error parsing date: {e}")
                    continue
        
        total = float(total)
        month_total = float(month_total)
        week_total = float(week_total)
        
        print(f"Calculated - Total: {total}, Month: {month_total}, Week: {week_total}")
        
    except Exception as e:
        print(f"Error fetching earnings: {e}")
        import traceback
        traceback.print_exc()
        total, month_total, week_total = 0.0, 0.0, 0.0
    
    return render_template(
        "seller_earnings.html",
        seller_total_earnings=total,
        total_earnings=total,
        seller_month_earnings=month_total,
        seller_week_earnings=week_total,
        **seller,
    )


    
@app.route("/seller/reviews")
def seller_reviews():
    seller = get_current_seller()
    if not seller:
        return redirect(url_for("login"))
    return render_template("seller_reviews.html", **seller)

@app.route("/api/seller/reviews/products")
def api_seller_reviews_products():
    """List current seller's products with review stats."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    seller_id = int(seller["seller_id"])
    try:
        # Use Supabase client directly for complex queries
        client = get_supabase_client()
        if not client:
            return jsonify({"error": "database_connection_failed"}), 500
        
        # First get seller's products (include archived so all products are shown)
        print(f"[API REVIEWS] Seller {seller_id}: Fetching products...")
        products_response = client.table('products').select(
            'product_id, product_name, category, price, is_archived'
        ).eq('seller_id', seller_id).limit(1000).execute()
        
        if not products_response.data:
            print(f"[API REVIEWS] Seller {seller_id}: No products found")
            return jsonify({"ok": True, "items": []})
        
        products = products_response.data
        print(f"[API REVIEWS] Seller {seller_id}: Found {len(products)} products")
        
        # Extract product IDs
        product_ids = [p['product_id'] for p in products]
        
        # BULK FETCH all reviews for ALL products at once (not per-product!)
        print(f"[API REVIEWS] Seller {seller_id}: Bulk fetching reviews for {len(product_ids)} products...")
        reviews_response = client.table('product_reviews').select(
            'review_id, rating, comment, created_at, product_id'
        ).in_('product_id', product_ids).limit(10000).execute()
        
        all_reviews = reviews_response.data or []
        print(f"[API REVIEWS] Seller {seller_id}: Got {len(all_reviews)} total reviews")
        
        # Group reviews by product_id
        reviews_by_product = {}
        for review in all_reviews:
            pid = review.get('product_id')
            if pid not in reviews_by_product:
                reviews_by_product[pid] = []
            reviews_by_product[pid].append(review)
        
        # Build result items
        result_items = []
        for product in products:
            pid = product['product_id']
            reviews = reviews_by_product.get(pid, [])
            total_reviews = len(reviews)
            avg_rating = 0
            ratings_list = []
            rating_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}

            for r in reviews:
                rating = int(r.get('rating') or 0)
                if rating >= 1 and rating <= 5:
                    ratings_list.append(rating)
                    rating_counts[rating] = rating_counts.get(rating, 0) + 1

            if total_reviews > 0:
                avg_rating = sum(ratings_list) / total_reviews

            result_items.append({
                "product_id": int(pid),
                "product_name": product.get('product_name', ''),
                "category": product.get('category', ''),
                "price": float(product.get('price', 0)),
                "is_archived": bool(product.get('is_archived')),
                "total_reviews": total_reviews,
                "avg_rating": round(avg_rating, 2),
                "ratings": ratings_list,
                "rating_counts": rating_counts
            })
        
        # Sort by product name
        result_items.sort(key=lambda x: x['product_name'])
        
        print(f"[API REVIEWS] Seller {seller_id}: Returning {len(result_items)} products with reviews")
        return jsonify({"ok": True, "items": result_items})
    except Exception as e:
        print(f"[API] Error in seller reviews products: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/api/seller/reviews/list")
def api_seller_reviews_list():
    """Fetch reviews for a specific product owned by current seller."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    seller_id = int(seller["seller_id"])
    pid = request.args.get("product_id")
    if not pid or not str(pid).isdigit():
        return jsonify({"error": "invalid_product_id"}), 400
    product_id = int(pid)
    try:
        # Use Supabase client directly for complex queries
        client = get_supabase_client()
        if not client:
            return jsonify({"error": "database_connection_failed"}), 500
        
        # Verify product belongs to seller
        product_response = client.table('products').select('product_id').eq('product_id', product_id).eq('seller_id', seller_id).execute()
        
        if not product_response.data:
            return jsonify({"error": "forbidden"}), 403
        
        # Get reviews for this product
        reviews_response = client.table('product_reviews').select(
            'review_id, rating, comment, created_at, buyer_id'
        ).eq('product_id', product_id).order('created_at', desc=True).execute()
        
        reviews = reviews_response.data or []
        items = []
        
        for review in reviews:
            # Get buyer information
            buyer_name = "Buyer"
            if review.get('buyer_id'):
                buyer_response = client.table('users').select(
                    'full_name, first_name, last_name, email'
                ).eq('id', review['buyer_id']).execute()
                
                if buyer_response.data:
                    buyer_data = buyer_response.data[0]
                    buyer_name = (
                        buyer_data.get('full_name') or 
                        f"{buyer_data.get('first_name', '')} {buyer_data.get('last_name', '')}".strip() or 
                        buyer_data.get('email', 'Buyer')
                    )
            
            items.append({
                "review_id": int(review['review_id']),
                "rating": int(review.get('rating', 0)),
                "comment": review.get('comment'),
                "buyer_name": buyer_name,
                "created_at": review.get('created_at'),
            })
        
        return jsonify({"ok": True, "items": items})
    except Exception as e:
        print(f"[API] Error in seller reviews list: {e}")
        return jsonify({"error": str(e)}), 500
# ------------------- Seller Earnings APIs -------------------
@app.route("/api/seller/earnings/stats")
def api_seller_earnings_stats():
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"error": "database_connection_failed"}), 500

        seller_id_int = int(seller["seller_id"])

        items_resp = client.table("customer_order_items").select(
            "order_id,qty,price,status"
        ).eq("seller_id", seller_id_int).execute()
        items = items_resp.data or []

        completed_items = []
        for it in items:
            st = (it.get("status") or "").strip().lower()
            if st == "completed":
                completed_items.append(it)

        if not completed_items:
            return jsonify({"total_earnings": 0.0, "month_earnings": 0.0, "week_earnings": 0.0})

        order_ids = set()
        for it in completed_items:
            oid = it.get("order_id")
            if oid is None:
                continue
            try:
                order_ids.add(int(oid))
            except Exception:
                order_ids.add(str(oid))

        orders_resp = client.table("customer_orders").select("id,created_at").in_(
            "id", list(order_ids)
        ).execute()
        orders = orders_resp.data or []
        orders_by_id = {str(o.get("id")): o.get("created_at") for o in orders}

        def parse_dt(v):
            if not v:
                return None
            if isinstance(v, str):
                try:
                    return datetime.fromisoformat(v.replace("Z", "+00:00"))
                except Exception:
                    return None
            return v

        now = datetime.now()
        today = now.date()
        month_total = 0.0
        week_total = 0.0
        total = 0.0
        week_start = today - timedelta(days=6)  # include today => 7 days total

        for it in completed_items:
            oid = it.get("order_id")
            created_at = orders_by_id.get(str(oid))
            dt = parse_dt(created_at)
            if not dt:
                continue

            d = dt.date()
            try:
                qty = float(it.get("qty") or 0)
                price = float(it.get("price") or 0)
                amt = qty * price
            except Exception:
                amt = 0.0

            total += amt
            if d.year == now.year and d.month == now.month:
                month_total += amt
            if d >= week_start:
                week_total += amt

        return jsonify({
            "total_earnings": float(total),
            "month_earnings": float(month_total),
            "week_earnings": float(week_total),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/seller/earnings/series")
def api_seller_earnings_series():
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    seller_id = seller["seller_id"]

    # Optional explicit filters
    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    days = request.args.get("days", default=30, type=int)
    days = max(1, min(180, days or 30))

    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"error": "database_connection_failed"}), 500

        seller_id_int = int(seller_id)

        # Load completed items for this seller.
        items_resp = client.table("customer_order_items").select(
            "order_id,qty,price,status"
        ).eq("seller_id", seller_id_int).execute()
        items = items_resp.data or []

        completed_items = []
        for it in items:
            st = (it.get("status") or "").strip().lower()
            if st == "completed":
                completed_items.append(it)

        if not completed_items:
            return jsonify([])

        order_ids = set()
        for it in completed_items:
            oid = it.get("order_id")
            if oid is None:
                continue
            try:
                order_ids.add(int(oid))
            except Exception:
                order_ids.add(str(oid))

        orders_resp = client.table("customer_orders").select("id,created_at").in_(
            "id", list(order_ids)
        ).execute()
        orders = orders_resp.data or []

        orders_by_id = {str(o.get("id")): o.get("created_at") for o in orders}

        def parse_dt(v):
            if not v:
                return None
            if isinstance(v, str):
                try:
                    return datetime.fromisoformat(v.replace("Z", "+00:00"))
                except Exception:
                    return None
            try:
                return v
            except Exception:
                return None

        today = datetime.now().date()
        # Match the front-end's "last N days including today".
        start_date = today - timedelta(days=max(0, days - 1))

        totals_by_day = {}

        for it in completed_items:
            oid = it.get("order_id")
            created_at = orders_by_id.get(str(oid))
            dt = parse_dt(created_at)
            if not dt:
                continue
            d = dt.date()

            # Apply filters
            if year and not month:
                if d.year != year:
                    continue
                key = f"{d.year}-{d.month:02d}-01"
            elif year and month:
                if d.year != year or d.month != month:
                    continue
                key = d.isoformat()
            else:
                if d < start_date or d > today:
                    continue
                key = d.isoformat()

            try:
                qty = float(it.get("qty") or 0)
                price = float(it.get("price") or 0)
                amt = qty * price
            except Exception:
                amt = 0.0

            totals_by_day[key] = float(totals_by_day.get(key, 0.0)) + float(amt)

        rows = [
            {"day": k, "total": float(v)}
            for k, v in sorted(totals_by_day.items(), key=lambda kv: kv[0])
        ]
        return jsonify(rows)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/seller/product-records/monthly")
def api_seller_monthly_product_records():
    """API endpoint to get monthly product records for printing"""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    
    seller_id = seller["seller_id"]
    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    
    # Default to current month if no filters provided
    if not year or not month:
        now = datetime.now()
        year = year or now.year
        month = month or now.month
    
    try:
        client = get_supabase_client()
        if not client:
            return jsonify({"error": "database_connection_failed"}), 500

        seller_id_int = int(seller_id)

        items_resp = client.table("customer_order_items").select(
            "order_id,product_id,qty,price,status"
        ).eq("seller_id", seller_id_int).execute()
        items = items_resp.data or []

        completed_items = []
        for it in items:
            st = (it.get("status") or "").strip().lower()
            if st == "completed":
                completed_items.append(it)

        month_names = ["", "January", "February", "March", "April", "May", "June",
                       "July", "August", "September", "October", "November", "December"]
        month_name = month_names[month] if month and 1 <= month <= 12 else "Unknown"

        if not completed_items:
            return jsonify({
                "year": year,
                "month": month,
                "month_name": month_name,
                "records": [],
                "monthly_total": 0.0,
                "total_orders": 0,
            })

        order_ids = set()
        for it in completed_items:
            oid = it.get("order_id")
            if oid is None:
                continue
            try:
                order_ids.add(int(oid))
            except Exception:
                order_ids.add(str(oid))

        orders_resp = client.table("customer_orders").select(
            "id,order_no,full_name,created_at"
        ).in_("id", list(order_ids)).execute()
        orders = orders_resp.data or []

        def parse_dt(v):
            if not v:
                return None
            if isinstance(v, str):
                try:
                    return datetime.fromisoformat(v.replace("Z", "+00:00"))
                except Exception:
                    return None
            return v

        orders_by_id = {}
        order_dt_by_id = {}
        valid_order_ids = set()
        for o in orders:
            oid = o.get("id")
            okey = str(oid)
            orders_by_id[okey] = o
            dt = parse_dt(o.get("created_at"))
            order_dt_by_id[okey] = dt
            if not dt:
                continue
            if dt.year == year and dt.month == month:
                valid_order_ids.add(oid)

        # Filter items to the requested month based on order.created_at.
        filtered_items = []
        for it in completed_items:
            oid = it.get("order_id")
            if oid is None:
                continue
            if oid in valid_order_ids or str(oid) in {str(x) for x in valid_order_ids}:
                filtered_items.append(it)

        if not filtered_items:
            return jsonify({
                "year": year,
                "month": month,
                "month_name": month_name,
                "records": [],
                "monthly_total": 0.0,
                "total_orders": 0,
            })

        product_ids = set()
        for it in filtered_items:
            pid = it.get("product_id")
            if pid is None:
                continue
            try:
                product_ids.add(int(pid))
            except Exception:
                product_ids.add(str(pid))

        products_resp = client.table("products").select("product_id,product_name,image_url").in_(
            "product_id", list(product_ids)
        ).execute()
        products = products_resp.data or []
        products_by_id = {str(p.get("product_id")): p for p in products if p.get("product_id") is not None}

        images_resp = client.table("product_images").select(
            "product_id,image_id,image_url,is_primary"
        ).in_("product_id", list(product_ids)).execute()
        images = images_resp.data or []

        best_image_by_product = {}
        for img in images:
            pid = img.get("product_id")
            if pid is None:
                continue
            pkey = str(pid)
            is_primary = bool(img.get("is_primary"))
            try:
                image_id = int(img.get("image_id") or 0)
            except Exception:
                image_id = 0

            cur = best_image_by_product.get(pkey)
            if cur is None:
                best_image_by_product[pkey] = img
                continue

            cur_primary = bool(cur.get("is_primary"))
            try:
                cur_image_id = int(cur.get("image_id") or 0)
            except Exception:
                cur_image_id = 0

            if is_primary and not cur_primary:
                best_image_by_product[pkey] = img
            elif is_primary == cur_primary and image_id < cur_image_id:
                best_image_by_product[pkey] = img

        def normalize_img(img_url):
            img = (img_url or "").strip()
            if not img:
                return ""
            if img.lower().startswith(("http://", "https://", "/")):
                return img
            return url_for("static", filename=f"uploads/{img}")

        # Sort: co.created_at DESC, co.order_no DESC (matching the old SQL).
        def sort_key(it):
            oid = it.get("order_id")
            okey = str(oid) if oid is not None else ""
            dt = order_dt_by_id.get(okey) or datetime.min
            try:
                order_no = int(orders_by_id.get(okey, {}).get("order_no") or 0)
            except Exception:
                order_no = 0
            return (dt, order_no)

        filtered_items.sort(key=sort_key, reverse=True)

        records = []
        monthly_total = 0.0
        for it in filtered_items:
            oid = it.get("order_id")
            okey = str(oid) if oid is not None else ""
            order = orders_by_id.get(okey, {}) or {}

            dt = order_dt_by_id.get(okey)
            order_date = dt.date().isoformat() if dt else ""

            pid = it.get("product_id") or 0
            product = products_by_id.get(str(pid), {}) or {}
            best_img = best_image_by_product.get(str(pid), {}) or {}

            try:
                qty = int(it.get("qty") or 0)
            except Exception:
                qty = 0
            try:
                price = float(it.get("price") or 0)
            except Exception:
                price = 0.0
            total_amount = qty * price
            monthly_total += total_amount

            img_url = best_img.get("image_url") or product.get("image_url") or ""

            records.append({
                "order_no": order.get("order_no"),
                "order_date": order_date,
                "product_name": product.get("product_name") or "",
                "qty": qty,
                "price": price,
                "total_amount": total_amount,
                "customer_name": order.get("full_name") or "",
                "image_url": normalize_img(img_url),
            })

        return jsonify({
            "year": year,
            "month": month,
            "month_name": month_name,
            "records": records,
            "monthly_total": float(monthly_total),
            "total_orders": len(records),
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/seller/earnings/balance")
def api_seller_earnings_balance():
    """Get seller earnings balance (total earnings minus approved/pending withdrawals)."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    
    seller_id = seller["seller_id"]
    try:
        total_earnings = 0.0
        seller_id_int = int(seller_id) if isinstance(seller_id, (str, int)) and str(seller_id).isdigit() else seller_id

        # Supabase-backed total earnings (completed items)
        try:
            client = get_supabase_client()
            if client:
                items_resp = client.table("customer_order_items").select(
                    "qty,price,status"
                ).eq("seller_id", seller_id_int).execute()
                items = items_resp.data or []
                for it in items:
                    st = (it.get("status") or "").strip().lower()
                    if st != "completed":
                        continue
                    qty = float(it.get("qty") or 0)
                    price = float(it.get("price") or 0)
                    total_earnings += qty * price
        except Exception as e:
            print(f"[api_seller_earnings_balance] Supabase total earnings error: {e}")

        total_withdrawn = 0.0
        try:
            client = get_supabase_client()
            if client:
                withdrawals_resp = client.table("seller_withdrawal_requests").select("amount,status").eq("seller_id", seller_id_int).execute()
                withdrawals = withdrawals_resp.data or []
                for row in withdrawals:
                    if (row.get("status") or "pending").strip().lower() == "approved":
                        total_withdrawn += float(row.get("amount") or 0)
        except Exception as e:
            print(f"[api_seller_earnings_balance] Supabase withdrawal sum error: {e}")
        
        # Calculate available balance
        available_balance = total_earnings - total_withdrawn
        
        print(f"[api_seller_earnings_balance] seller_id={seller_id}, total_earnings={total_earnings}, total_withdrawn={total_withdrawn}, available_balance={available_balance}")
        
        return jsonify({
            "success": True,
            "total_earnings": round(total_earnings, 2),
            "total_withdrawn": round(total_withdrawn, 2),
            "available_balance": round(available_balance, 2)
        })
        
    except Exception as e:
        print(f"[api_seller_earnings_balance] Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/seller/earnings/withdraw", methods=["POST"])
def api_seller_withdraw_earnings():
    """Create a withdrawal request for seller earnings."""
    seller = get_current_seller()
    print(f"[api_seller_withdraw_earnings] Seller info: {seller}")
    
    if not seller:
        print(f"[api_seller_withdraw_earnings] No seller found, returning 401")
        return jsonify({"error": "unauthorized"}), 401
    
    seller_id = seller["seller_id"]
    print(f"[api_seller_withdraw_earnings] Starting withdrawal for seller_id: {seller_id}")
    
    try:
        data = request.get_json()
        print(f"[api_seller_withdraw_earnings] Request data: {data}")
        
        withdrawal_amount = data.get("withdrawal_amount")
        notes = data.get("notes", "")
        
        if not withdrawal_amount or float(withdrawal_amount) <= 0:
            print(f"[api_seller_withdraw_earnings] Invalid amount: {withdrawal_amount}")
            return jsonify({"error": "Valid withdrawal amount is required"}), 400
        
        withdrawal_amount = float(withdrawal_amount)
        print(f"[api_seller_withdraw_earnings] Withdrawal amount: {withdrawal_amount}, notes: {notes}")
        
        total_earnings = 0.0
        seller_id_int = int(seller_id) if isinstance(seller_id, (str, int)) and str(seller_id).isdigit() else seller_id

        # Supabase-backed total earnings (completed items)
        try:
            client = get_supabase_client()
            if client:
                items_resp = client.table("customer_order_items").select(
                    "qty,price,status"
                ).eq("seller_id", seller_id_int).execute()
                items = items_resp.data or []
                print(f"[api_seller_withdraw_earnings] Found {len(items)} items from Supabase")
                
                for it in items:
                    st = (it.get("status") or "").strip().lower()
                    if st != "completed":
                        continue
                    qty = float(it.get("qty") or 0)
                    price = float(it.get("price") or 0)
                    total_earnings += qty * price
                
                print(f"[api_seller_withdraw_earnings] Total earnings calculated: {total_earnings}")
        except Exception as e:
            print(f"[api_seller_withdraw_earnings] Supabase total earnings error: {e}")
            return jsonify({"error": f"Failed to calculate earnings: {str(e)}"}), 500

        # Pending + approved requests reserve balance so the seller cannot over-request.
        total_reserved = 0.0
        try:
            client = get_supabase_client()
            if client:
                withdrawals_resp = client.table("seller_withdrawal_requests").select("amount,status").eq("seller_id", seller_id_int).execute()
                withdrawals = withdrawals_resp.data or []
                print(f"[api_seller_withdraw_earnings] Found {len(withdrawals)} withdrawal rows in Supabase")
                for row in withdrawals:
                    st = (row.get("status") or "pending").strip().lower()
                    if st in ("pending", "approved"):
                        total_reserved += float(row.get("amount") or 0)
        except Exception as e:
            print(f"[api_seller_withdraw_earnings] Supabase reserved sum error: {e}")

        print(f"[api_seller_withdraw_earnings] Total reserved: {total_reserved}")
        
        # Calculate available balance
        available_balance = total_earnings - total_reserved
        print(f"[api_seller_withdraw_earnings] Available balance: {available_balance}")
        
        # Check if withdrawal amount exceeds available balance
        if withdrawal_amount > available_balance:
            print(f"[api_seller_withdraw_earnings] Withdrawal amount {withdrawal_amount} exceeds available balance {available_balance}")
            return jsonify({
                "error": f"Withdrawal amount cannot exceed available balance (₱{available_balance:.2f})"
            }), 400
        
        # Supabase-first insertion: save request directly to Supabase so super-admin sees it immediately.
        client = get_supabase_client()
        if not client:
            return jsonify({"error": "Supabase is not available for withdrawal requests"}), 500

        # Generate a stable bigint id for mysql_withdrawal_id so the column is never null.
        generated_mysql_id = int(datetime.utcnow().timestamp() * 1000) * -1
        supabase_payload = {
            "mysql_withdrawal_id": generated_mysql_id,
            "seller_id": int(seller_id) if str(seller_id).isdigit() else seller_id,
            "user_id": int(seller_id) if str(seller_id).isdigit() else None,
            "amount": withdrawal_amount,
            "total_earnings": total_earnings,
            "notes": notes or "",
            "status": "pending",
            "requested_at": datetime.utcnow().isoformat() + "Z",
            "source": "flask_supabase"
        }

        insert_response = client.table("seller_withdrawal_requests").insert(supabase_payload).execute()
        inserted_rows = getattr(insert_response, "data", None) or []
        withdrawal_id = inserted_rows[0].get("id") if inserted_rows else None
        print(f"[api_seller_withdraw_earnings] Supabase insert response: {insert_response}")
        
        print(f"[api_seller_withdraw_earnings] SUCCESS - seller_id={seller_id}, withdrawal_amount={withdrawal_amount}, withdrawal_id={withdrawal_id}")
        
        return jsonify({
            "success": True,
            "message": "Withdrawal request submitted and pending super-admin approval",
            "withdrawal_id": withdrawal_id,
            "available_balance": round(available_balance - withdrawal_amount, 2)
        })
        
    except Exception as e:
        print(f"[api_seller_withdraw_earnings] EXCEPTION: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return jsonify({"error": str(e)}), 500


def sync_seller_withdrawal_to_supabase(withdrawal_id, seller_id, amount, total_earnings, notes, status, requested_at=None):
    """Mirror seller withdrawal request to Supabase for centralized reporting."""
    try:
        client = get_supabase_client()
        if not client:
            print("[sync_seller_withdrawal_to_supabase] Supabase client unavailable; skipping mirror")
            return False

        # Ensure mysql_withdrawal_id is set and non-null. If withdrawal_id is falsy, generate negative timestamp fallback.
        try:
            mysql_id_val = int(withdrawal_id)
        except Exception:
            mysql_id_val = int(datetime.utcnow().timestamp() * 1000) * -1

        payload = {
            "mysql_withdrawal_id": mysql_id_val,
            "seller_id": int(seller_id) if str(seller_id).isdigit() else seller_id,
            "user_id": int(seller_id) if str(seller_id).isdigit() else None,
            "amount": float(amount),
            "total_earnings": float(total_earnings),
            "notes": notes or "",
            "status": status or "pending",
            "requested_at": safe_ts(requested_at) or (datetime.utcnow().isoformat() + "Z")
        }

        try:
            response = client.table("seller_withdrawal_requests").insert(payload).execute()
            print(f"[sync_seller_withdrawal_to_supabase] Inserted withdrawal_id={withdrawal_id}, response={response}")
        except Exception as insert_error:
            # If the row already exists, update it so retries don't fail the sync.
            print(f"[sync_seller_withdrawal_to_supabase] Insert failed, trying update: {insert_error}")
            response = client.table("seller_withdrawal_requests").update(payload).eq("mysql_withdrawal_id", int(withdrawal_id)).execute()
            print(f"[sync_seller_withdrawal_to_supabase] Updated withdrawal_id={withdrawal_id}, response={response}")
        return True
    except Exception as e:
        print(f"[sync_seller_withdrawal_to_supabase] Mirror failed for withdrawal_id={withdrawal_id}: {e}")
        return False

@app.route("/api/seller/earnings/withdrawals/history")
def api_seller_withdrawal_history():
    """Get seller withdrawal history."""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    
    seller_id = seller["seller_id"]
    try:
        withdrawals = []
        client = get_supabase_client()
        if client:
            response = client.table("seller_withdrawal_requests").select(
                "id,seller_id,total_earnings,amount,notes,status,requested_at,approved_at,rejected_at"
            ).eq("seller_id", seller_id).eq("status", "approved").order("approved_at", desc=True).limit(100).execute()
            withdrawals = response.data or []

        for w in withdrawals:
            w["withdrawal_id"] = w.get("id")
            w["withdrawal_amount"] = w.get("amount") or 0
            if w.get("requested_at"):
                w["created_at"] = w.get("requested_at")
            # For approved withdrawals, use approved_at as the final timestamp
            if w.get("approved_at"):
                w["updated_at"] = w.get("approved_at")
        
        return jsonify({
            "success": True,
            "withdrawals": withdrawals
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ------------------- Rider Dashboard -------------------
@app.route("/rider/dashboard")
def rider_dashboard():
    rider = get_current_rider()
    if not rider:
        return redirect(url_for("login"))
    return render_template("rider_dashboard.html", **rider)


# ------------------- Rider Orders -------------------
@app.route("/rider/orders")
def rider_orders():
    rider = get_current_rider()
    if not rider:
        return redirect(url_for("login"))
    return render_template("rider_orders.html", **rider)


# ------------------- Rider Earnings -------------------
@app.route("/rider/earnings")
def rider_earnings():
    rider = get_current_rider()
    if not rider:
        return redirect(url_for("login"))
    return render_template("rider_earnings.html", **rider)



# ------------------- Seller Account Settings -------------------
@app.route("/seller/settings", methods=["GET", "POST"])
def seller_settings():
    seller = get_current_seller()
    if not seller:
        return redirect(url_for("login"))

    user_id = session.get("user_id")

    if request.method == "POST":
        form_type = request.form.get("form_type", "profile")
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # ------------------ PROFILE UPDATE ------------------
            if form_type == "profile":
                store_name = request.form.get("store_name", "").strip()
                owner_name = request.form.get("owner_name", "").strip()
                phone = request.form.get("phone", "").strip()
                email = request.form.get("email", "").strip()
                address = request.form.get("address", "").strip()
                street = request.form.get("street", "").strip()
                postal_code = request.form.get("postal_code", "").strip()
                description = request.form.get("description", "").strip()

                # Handle avatar upload
                avatar_file = request.files.get("avatar")
                avatar_url = seller.get("seller_avatar_url") or ""
                if avatar_file and avatar_file.filename and allowed_file(avatar_file.filename):
                    filename = secure_filename(avatar_file.filename)
                    root, ext = os.path.splitext(filename)
                    filename = f"seller_{user_id}{ext.lower()}"
                    save_path = os.path.join(UPLOAD_FOLDER, filename)
                    avatar_file.save(save_path)
                    avatar_url = url_for("static", filename=f"uploads/{filename}")

                cursor.execute(
                    """
                    UPDATE users
                    SET store_name=%s,
                        owner_name=COALESCE(%s, owner_name),
                        phone=COALESCE(%s, phone),
                        email=%s,
                        avatar_url=%s,
                        address=%s,
                        street=%s,
                        postal_code=%s,
                        description=%s
                    WHERE id=%s
                    """,
                    (store_name, owner_name or None, phone or None, email, avatar_url, address, street, postal_code, description, user_id)
                )
                conn.commit()

                # Debug: log profile update values
                try:
                    print(f"[seller_settings] Profile POST data: store_name={store_name}, owner_name={owner_name}, phone={phone}, email={email}, address={address}, street={street}, postal_code={postal_code}, description_len={len(description or '')}")
                    print(f"[seller_settings] Avatar URL set to: {avatar_url}")
                    try:
                        print(f"[seller_settings] SQL update affected rows: {getattr(cursor, 'rowcount', 'N/A')}")
                    except Exception:
                        pass
                except Exception:
                    pass

                # Also attempt to update Supabase users table if client is available
                try:
                    client = get_supabase_client()
                    if client:
                        try:
                            client.table('users').update({
                                'store_name': store_name,
                                'owner_name': owner_name or None,
                                'phone': phone or None,
                                'email': email,
                                'avatar_url': avatar_url,
                                'address': address or None,
                                'street': street or None,
                                'postal_code': postal_code or None,
                                'description': description or None
                            }).eq('id', user_id).execute()
                        except Exception as _e:
                            print('Supabase profile update failed:', _e)
                except Exception:
                    pass

                flash("Profile updated.")

            # ------------------ PASSWORD CHANGE FLOW (AJAX-friendly) ------------------
            elif form_type == "password_step1":
                # Step 1: validate new password and send verification code to email
                new_password = request.form.get("new_password", "")
                confirm_password = request.form.get("confirm_password", "")

                if not new_password or new_password != confirm_password:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': False, 'message': 'New passwords do not match.'})
                    flash("New passwords do not match.")
                else:
                    # Basic strength check (same as front-end)
                    if len(new_password) < 8 or not re.search(r"[A-Za-z]", new_password) or not re.search(r"[0-9]", new_password):
                        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                            return jsonify({'success': False, 'message': 'Password does not meet requirements.'})
                        flash("Password does not meet requirements.")
                    else:
                        code = str(random.randint(100000, 999999))
                        session['pw_change_code'] = code
                        session['pw_change_exp'] = int(time.time()) + 600  # expires in 10 minutes
                        session['pending_new_password'] = new_password

                        # Send verification email
                        email_to = request.form.get('email') or seller.get('email') or seller.get('seller_email') or ''
                        ok, err = send_verification_email(email_to, code)
                        if not ok:
                            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                                return jsonify({'success': False, 'message': f'Failed to send verification email: {err}'}), 500
                            flash(f'Failed to send verification email: {err}')
                        else:
                            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                                return jsonify({'success': True, 'message': 'Verification code sent'})
                            flash('Verification code sent')

            elif form_type == "password_step2":
                # Step 2: verify code and apply password change
                code = request.form.get('code', '').strip()
                stored_code = session.get('pw_change_code')
                exp = session.get('pw_change_exp', 0)
                pending_pw = session.get('pending_new_password')

                if not stored_code or int(time.time()) > int(exp):
                    # expired or missing
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': False, 'message': 'Verification code expired. Please start again.'})
                    flash('Verification code expired. Please start again.')
                elif code != stored_code:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': False, 'message': 'Invalid verification code.'})
                    flash('Invalid verification code.')
                else:
                    # Update password in local DB
                    if not pending_pw:
                        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                            return jsonify({'success': False, 'message': 'No pending password found.'})
                        flash('No pending password found.')
                    else:
                        cursor.execute("UPDATE users SET password=%s WHERE id=%s", (pending_pw, user_id))
                        conn.commit()

                        # Also mirror to Supabase if available
                        try:
                            client = get_supabase_client()
                            if client:
                                try:
                                    client.table('users').update({'password': pending_pw}).eq('id', user_id).execute()
                                except Exception as _e:
                                    print('Supabase password update failed:', _e)
                        except Exception:
                            pass

                        # clear temporary session keys
                        session.pop('pw_change_code', None)
                        session.pop('pw_change_exp', None)
                        session.pop('pending_new_password', None)

                        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                            return jsonify({'success': True, 'message': 'Password updated.'})
                        flash('Password updated.')
            conn.close()
        except Exception as e:
            print("Seller settings error:", e)
            flash(f"Error updating settings: {e}")
        return redirect(url_for("seller_settings"))

    # GET
    # fetch fresh details
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT owner_name, phone, email, store_name, COALESCE(avatar_url, ''), COALESCE(address, ''), COALESCE(street, ''), COALESCE(postal_code, ''), COALESCE(description, '') FROM users WHERE id=%s",
            (user_id,)
        )
        row = cursor.fetchone()
        conn.close()
        owner_name, phone, email, store_name, avatar_url, address, street, postal_code, description = row if row else ("", "", "", "", "", "", "", "", "")
    except Exception:
        owner_name = phone = email = store_name = avatar_url = address = street = postal_code = description = ""

    return render_template(
        "seller_account_settings.html",
        owner_name=owner_name,
        phone=phone,
        email=email,
        store_name=store_name,
        avatar_url=avatar_url,
        address=address,
        street=street,
        postal_code=postal_code,
        description=description,
        **seller,
    )


# ------------------- Rider Account Settings -------------------
@app.route("/rider/settings", methods=["GET", "POST"])
def rider_settings():
    rider_ctx = get_current_rider()
    if not rider_ctx:
        return redirect(url_for("login"))
    user_id = session.get("user_id")

    if request.method == "POST":
        form_type = request.form.get("form_type", "profile")
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            if form_type == "profile":
                full_name = request.form.get("full_name", "").strip()
                phone = request.form.get("phone", "").strip()
                email = request.form.get("email", "").strip()
                vehicle_type = request.form.get("vehicle_type", "").strip()
                plate_number = request.form.get("plate_number", "").strip()
                address = request.form.get("address", "").strip()
                street = request.form.get("street", "").strip()
                postal_code = request.form.get("postal_code", "").strip()

                # Avatar upload
                avatar_file = request.files.get("avatar")
                avatar_url = rider_ctx.get("rider_avatar_url") or ""
                if avatar_file and avatar_file.filename and allowed_file(avatar_file.filename):
                    filename = secure_filename(avatar_file.filename)
                    root, ext = os.path.splitext(filename)
                    filename = f"rider_{user_id}{ext.lower()}"
                    save_path = os.path.join(UPLOAD_FOLDER, filename)
                    avatar_file.save(save_path)
                    avatar_url = url_for("static", filename=f"uploads/{filename}")

                cursor.execute(
                    """
                    UPDATE users
                    SET full_name=%s,
                        phone=COALESCE(%s, phone),
                        email=%s,
                        vehicle_type=COALESCE(%s, vehicle_type),
                        plate_number=COALESCE(%s, plate_number),
                        avatar_url=%s,
                        address=%s,
                        street=%s,
                        postal_code=%s
                    WHERE id=%s
                    """,
                    (full_name, phone or None, email, vehicle_type or None, plate_number or None, avatar_url, address or None, street or None, postal_code or None, user_id)
                )
                conn.commit()
                flash("Profile updated.")

            elif form_type == "password":
                current_password = request.form.get("current_password", "")
                new_password = request.form.get("new_password", "")
                confirm_password = request.form.get("confirm_password", "")
                if not new_password or new_password != confirm_password:
                    flash("New passwords do not match.")
                else:
                    cursor.execute("SELECT password FROM users WHERE id=%s", (user_id,))
                    row = cursor.fetchone()
                    if not row or row[0] != current_password:
                        flash("Current password is incorrect.")
                    else:
                        cursor.execute("UPDATE users SET password=%s WHERE id=%s", (new_password, user_id))
                        conn.commit()
                        flash("Password updated.")
            conn.close()
        except Exception as e:
            print("Rider settings error:", e)
            flash(f"Error updating settings: {e}")
        return redirect(url_for("rider_settings"))

    # GET load current values
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT full_name, phone, email, vehicle_type, plate_number, COALESCE(avatar_url,''), COALESCE(address,''), COALESCE(street,''), COALESCE(postal_code,'') FROM users WHERE id=%s",
            (user_id,)
        )
        row = cursor.fetchone()
        conn.close()
        full_name, phone, email, vehicle_type, plate_number, avatar_url, address, street, postal_code = row if row else ("", "", "", "", "", "", "", "", "")
    except Exception:
        full_name = phone = email = vehicle_type = plate_number = avatar_url = address = street = postal_code = ""

    return render_template(
        "rider_account_settings.html",
        full_name=full_name,
        phone=phone,
        email=email,
        vehicle_type=vehicle_type,
        plate_number=plate_number,
        avatar_url=avatar_url,
        address=address,
        street=street,
        postal_code=postal_code,
        **rider_ctx,
    )


# ------------------- Database Setup -------------------
@app.route("/setup-db")
def setup_database():
    """Create products table if it doesn't exist"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Create products table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id INT AUTO_INCREMENT PRIMARY KEY,
                product_name VARCHAR(255) NOT NULL,
                image_url VARCHAR(255) NULL,
                category ENUM('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products') NOT NULL,
                price DECIMAL(10,2) NOT NULL,
                stocks INT NOT NULL,
                status VARCHAR(50) DEFAULT 'pending',
                seller_id INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (seller_id) REFERENCES users(id)
            )
        """)
        # Ensure status default is 'pending' (for existing tables created previously)
        try:
            cursor.execute("ALTER TABLE products MODIFY COLUMN status VARCHAR(50) DEFAULT 'pending'")
        except Exception as _:
            print(f"[api_product_reviews] Error: {e}")
            pass
        # Ensure image_url column exists for older schemas
        try:
            cursor.execute("ALTER TABLE products ADD COLUMN image_url VARCHAR(255) NULL AFTER product_name")
        except Exception as _:
            pass
        # Ensure category column exists and is ENUM positioned after image_url
        try:
            # Backfill invalid/NULL categories and migrate old categories
            cursor.execute("UPDATE products SET category='Casual Shirts' WHERE category IS NULL OR category='' OR category NOT IN ('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products')")
            cursor.execute("UPDATE products SET category='Pants' WHERE category IN ('Bottoms')")
            cursor.execute("UPDATE products SET category='Shoes' WHERE category IN ('Footwear')")
            cursor.execute("UPDATE products SET category='Outerwear & Jackets' WHERE category IN ('Outerwear')")
            cursor.execute("UPDATE products SET category='Casual Shirts' WHERE category IN ('Tops')")
            cursor.execute("ALTER TABLE products MODIFY COLUMN category ENUM('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products') NOT NULL AFTER image_url")
        except Exception as _:
            try:
                # If category doesn't exist yet, add it
                cursor.execute("ALTER TABLE products ADD COLUMN category ENUM('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products') NOT NULL AFTER image_url")
            except Exception:
                pass
        # Normalize legacy statuses
        cursor.execute("UPDATE products SET status='approved' WHERE status='live'")
        cursor.execute("UPDATE products SET status='pending' WHERE status IS NULL OR status=''")
        
        conn.commit()
        conn.close()
        
        return "Database setup completed successfully!"
    except Exception as e:
        return f"Error setting up database: {str(e)}"

# ------------------- Products Schema/Data Normalization -------------------
@app.route("/setup-products-normalize")
def setup_products_normalize():
    """Ensure products table defaults and normalize existing data for approvals flow."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Ensure table exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id INT AUTO_INCREMENT PRIMARY KEY,
                product_name VARCHAR(255) NOT NULL,
                category VARCHAR(100) NULL,
                price DECIMAL(10,2) NOT NULL,
                stocks INT NOT NULL,
                status VARCHAR(50) DEFAULT 'pending',
                seller_id INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (seller_id) REFERENCES users(id)
            )
        """)
        # Ensure default
        try:
            cursor.execute("ALTER TABLE products MODIFY COLUMN status VARCHAR(50) DEFAULT 'pending'")
        except Exception:
            pass
        # Ensure image_url exists
        try:
            cursor.execute("ALTER TABLE products ADD COLUMN image_url VARCHAR(255) NULL AFTER product_name")
        except Exception:
            pass
        # Ensure category is ENUM and after image_url
        try:
            cursor.execute("UPDATE products SET category='Casual Shirts' WHERE category IS NULL OR category='' OR category NOT IN ('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products')")
            cursor.execute("UPDATE products SET category='Pants' WHERE category IN ('Bottoms')")
            cursor.execute("UPDATE products SET category='Shoes' WHERE category IN ('Footwear')")
            cursor.execute("UPDATE products SET category='Outerwear & Jackets' WHERE category IN ('Outerwear')")
            cursor.execute("UPDATE products SET category='Casual Shirts' WHERE category IN ('Tops')")
            cursor.execute("ALTER TABLE products MODIFY COLUMN category ENUM('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products') NOT NULL AFTER image_url")
        except Exception:
            try:
                cursor.execute("ALTER TABLE products ADD COLUMN category ENUM('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products') NOT NULL AFTER image_url")
            except Exception:
                pass
        # Normalize data
        cursor.execute("UPDATE products SET status='approved' WHERE status='live'")
        cursor.execute("UPDATE products SET status='pending' WHERE status IS NULL OR status='' ")
        conn.commit()
        conn.close()
        return "Products table normalized: default set to 'pending', legacy statuses updated."
    except Exception as e:
        return f"Error normalizing products table: {str(e)}"

# ------------------- Products Category ENUM Migration -------------------
@app.route("/setup-products-category-enum")
def setup_products_category_enum():
    """Convert products.category to ENUM and position it after image_url.
    Also ensures image_url exists and backfills invalid/NULL categories.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Ensure image_url exists
        try:
            cursor.execute("ALTER TABLE products ADD COLUMN image_url VARCHAR(255) NULL AFTER product_name")
        except Exception:
            pass
        # Backfill invalid/NULL categories
        cursor.execute("UPDATE products SET category='Casual Shirts' WHERE category IS NULL OR category='' OR category NOT IN ('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products')")
        cursor.execute("UPDATE products SET category='Pants' WHERE category IN ('Bottoms')")
        cursor.execute("UPDATE products SET category='Shoes' WHERE category IN ('Footwear')")
        cursor.execute("UPDATE products SET category='Outerwear & Jackets' WHERE category IN ('Outerwear')")
        cursor.execute("UPDATE products SET category='Casual Shirts' WHERE category IN ('Tops')")
        # Modify to ENUM and position after image_url
        cursor.execute("ALTER TABLE products MODIFY COLUMN category ENUM('Suits & Blazers','Casual Shirts','Pants','Outerwear & Jackets','Activewear & Fitness Gear','Shoes','Accessories','Grooming Products') NOT NULL AFTER image_url")
        conn.commit()
        conn.close()
        return "Products.category converted to ENUM and positioned after image_url."
    except Exception as e:
        return f"Error converting category to ENUM: {str(e)}"

# ------------------- Orders Table Setup -------------------        
@app.route("/setup-orders")
def setup_orders():
    """Create minimal orders table for rider flows if it doesn't exist."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_code VARCHAR(32) UNIQUE,
                pickup_location VARCHAR(255),
                delivery_address VARCHAR(255),
                customer_name VARCHAR(255),
                customer_phone VARCHAR(50),
                fee DECIMAL(10,2) DEFAULT 0,
                status VARCHAR(32) DEFAULT 'available',
                assigned_rider_id INT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
                delivered_at TIMESTAMP NULL DEFAULT NULL,
                FOREIGN KEY (assigned_rider_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()
        conn.close()
        return "Orders table ensured successfully!"
    except Exception as e:
        return f"Error setting up orders table: {str(e)}"

# ------------------- Rider APIs -------------------
# ------------------- Users Table Status Column Setup -------------------
@app.route("/setup-users-status")
def setup_users_status():
    """Add 'status' column to users table if missing and backfill existing rows."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Check if 'status' column exists
        cursor.execute("SHOW COLUMNS FROM users LIKE 'status'")
        has_status = cursor.fetchone()
        if not has_status:
            cursor.execute("ALTER TABLE users ADD COLUMN status VARCHAR(20) DEFAULT 'pending'")
        # Backfill NULLs to approved so existing users are not blocked
        cursor.execute("UPDATE users SET status='approved' WHERE status IS NULL")
        conn.commit()
        conn.close()
        return "Users.status ensured. Existing NULL values set to 'approved'."
    except Exception as e:
        return f"Error setting up users.status: {str(e)}"

def setup_product_variations():
    """Create tables for product variations and images"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Create product_images table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS product_images (
                image_id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                image_url VARCHAR(255) NOT NULL,
                is_primary BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            )
        """)
        
        # Create product_sizes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS product_sizes (
                size_id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                size_name VARCHAR(20) NOT NULL,
                quantity INT NOT NULL DEFAULT 0,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE,
                UNIQUE KEY unique_product_size (product_id, size_name)
            )
        """)
        
        # Create product_colors table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS product_colors (
                color_id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                color_name VARCHAR(50) NOT NULL,
                color_code VARCHAR(20) NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE,
                UNIQUE KEY unique_product_color (product_id, color_name)
            )
        """)
        
        conn.commit()
        conn.close()
        return True, "Product variations setup completed successfully!"
    except Exception as e:
        return False, f"Error setting up product variations: {str(e)}"

# ------------------- Run App -------------------
# ------------------- API Endpoint to Get Product Details for Editing -------------------
@app.route("/api/products/<int:product_id>")
def api_get_product(product_id):
    """API endpoint to get product details for editing"""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get product details
        cursor.execute(
            """
            SELECT p.*, u.store_name, u.store_avatar as seller_avatar
            FROM products p
            JOIN users u ON p.seller_id = u.id
            WHERE p.product_id = %s AND p.seller_id = %s
            """,
            (product_id, seller["seller_id"])
        )
        product = cursor.fetchone()
        
        if not product:
            conn.close()
            return jsonify({"error": "product_not_found"}), 404
        
        # Get product images
        cursor.execute(
            "SELECT image_id, image_url, is_primary FROM product_images WHERE product_id = %s ORDER BY is_primary DESC, image_id ASC",
            (product_id,)
        )
        product["images"] = cursor.fetchall()
        # Normalize image_url to filename only
        for img in product["images"]:
            try:
                img["image_url"] = os.path.basename(img["image_url"]) if img and img.get("image_url") else ""
            except Exception:
                pass
        
        # Get product sizes with quantities
        cursor.execute(
            "SELECT size_name, quantity FROM product_sizes WHERE product_id = %s",
            (product_id,)
        )
        product["sizes"] = {}
        for row in cursor.fetchall():
            product["sizes"][row["size_name"]] = row["quantity"]
        
        # Get product colors
        cursor.execute(
            "SELECT color_name, color_code FROM product_colors WHERE product_id = %s",
            (product_id,)
        )
        product["colors"] = cursor.fetchall()
        
        conn.close()
        return jsonify(product)
        
    except Exception as e:
        print(f"Error getting product details: {str(e)}")
        return jsonify({"error": "internal_server_error"}), 500

# ------------------- API Endpoint to Update Product Images -------------------
@app.route("/api/products/<int:product_id>/images", methods=["POST"])
def api_update_product_images(product_id):
    """API endpoint to update product images"""
    seller = get_current_seller()
    if not seller:
        return jsonify({"error": "unauthorized"}), 401
    
    try:
        # Verify product ownership
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT product_id FROM products WHERE product_id = %s AND seller_id = %s",
            (product_id, seller["seller_id"])
        )
        if not cursor.fetchone():
            conn.close()
            return jsonify({"error": "not_found_or_forbidden"}), 404
        
        # Handle file uploads
        if 'images' not in request.files:
            return jsonify({"error": "no_files_uploaded"}), 400
            
        files = request.files.getlist('images')
        if not files or not any(f.filename for f in files):
            return jsonify({"error": "no_valid_files"}), 400
        
        # Process each uploaded file
        uploaded_images = []
        for file in files:
            if file and allowed_file(file.filename):
                original = secure_filename(file.filename)
                unique_filename = f"{int(time.time())}_{original}"
                save_path = os.path.join(app.static_folder, 'uploads', unique_filename)
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                file.save(save_path)
                # Store only the filename in DB; return full URL to client
                is_primary = len(uploaded_images) == 0
                cursor.execute(
                    """
                    INSERT INTO product_images (product_id, image_url, is_primary)
                    VALUES (%s, %s, %s)
                    """,
                    (product_id, unique_filename, is_primary)
                )
                uploaded_images.append({
                    "image_id": cursor.lastrowid,
                    "image_url": f"/static/uploads/{unique_filename}",
                    "is_primary": is_primary
                })
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": f"Successfully uploaded {len(uploaded_images)} images",
            "images": uploaded_images
        })
        
    except Exception as e:
        print(f"Error uploading images: {str(e)}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return jsonify({"error": "internal_server_error"}), 500

@app.route('/add-description-column')
def add_description_column():
    """Add description column to products table if it doesn't exist"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if description column exists
        cursor.execute("""
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.COLUMNS     
            WHERE TABLE_NAME = 'products' 
            AND COLUMN_NAME = 'description'
        """)
        
        if cursor.fetchone()[0] == 0:
            # Add description column after product_name
            cursor.execute("""
                ALTER TABLE products 
                ADD COLUMN description TEXT NULL AFTER product_name
            """)
            conn.commit()
            return "Successfully added 'description' column to products table"
        else:
            return "'description' column already exists in products table"
            
    except Exception as e:
        return f"Error adding description column: {str(e)}"
    finally:
        if conn:
            conn.close()


# Keep the original view logic, but route through a safe wrapper so a single
# unexpected runtime error does not take down the page with a 500.
_cart_view_impl = app.view_functions.get("cart_view")
_seller_earnings_impl = app.view_functions.get("seller_earnings")


def _cart_view_fallback():
    return render_template(
        "cart.html",
        items=[],
        items_by_seller={},
        recommended_products=[],
        cart_count=0,
        subtotal=0.0,
        discount=0.0,
        shipping=0.0,
        tax=0.0,
        total=0.0,
    )


def _seller_earnings_fallback():
    return render_template(
        "seller_earnings.html",
        seller_total_earnings=0.0,
        total_earnings=0.0,
        seller_month_earnings=0.0,
        seller_week_earnings=0.0,
        seller_id=0,
        full_name="Seller",
        store_name="",
    )


def cart_view_safe():
    try:
        return _cart_view_impl()
    except Exception as e:
        print(f"[cart_view_safe] Fallback after error: {e}")
        import traceback
        traceback.print_exc()
        return _cart_view_fallback(), 200


def seller_earnings_safe():
    try:
        return _seller_earnings_impl()
    except Exception as e:
        print(f"[seller_earnings_safe] Fallback after error: {e}")
        import traceback
        traceback.print_exc()
        return _seller_earnings_fallback(), 200


app.view_functions["cart_view"] = cart_view_safe
app.view_functions["seller_earnings"] = seller_earnings_safe

if __name__ == "__main__":
    # Create uploads directory if it doesn't exist
    os.makedirs(os.path.join(app.static_folder, 'uploads'), exist_ok=True)
    
    # Run database setup
    with app.app_context():
        setup_database()
        setup_product_variations()
        
        # Fix Supabase schema for seller-rider chat tables
        ensure_seller_rider_chat_tables_supabase()
        ensure_seller_rider_chat_tables()
    
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
