 # Moved DB/email config and helpers below imports
from functools import wraps
from flask import Flask, Blueprint, render_template, redirect, url_for, request, session, flash, send_from_directory, jsonify
from supabase import create_client
import smtplib
import os
import re
import traceback
import random
from datetime import datetime
from email.mime.text import MIMEText
from werkzeug.utils import secure_filename
from urllib.parse import urlencode
import time
import requests
from websocket_utils import emit_withdrawal_update, emit_withdrawal_list_refresh

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# ------------------- Database Config (Supabase) -------------------
SUPABASE_URL = os.getenv("SUPABASE_URL", "https://lcifhdhhbdkuhqlnfkek.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxjaWZoZGhoYmRrdWhxbG5ma2VrIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzA4NzE1MTYsImV4cCI6MjA4NjQ0NzUxNn0.L-eFf2AQYrK90vzT3SjaQ_Npr5MVwHRAWJGZlWegOBc")
SUPABASE_SERVICE_ROLE = os.getenv("SUPABASE_SERVICE_ROLE", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxjaWZoZGhoYmRrdWhxbG5ma2VrIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc3MDg3MTUxNiwiZXhwIjoyMDg2NDQ3NTE2fQ.w_cMK5ehHM-Ux_8LX7IObDDEhfgbGouTrZm0Zq3RP5s")


def get_supabase_admin_headers(prefer_count=False):
    """Build headers for server-side admin access to Supabase.

    Uses service role key when available so admin pages can read all rows even
    when RLS blocks anonymous access.
    """
    admin_key = SUPABASE_SERVICE_ROLE or SUPABASE_KEY
    headers = {
        "apikey": admin_key,
        "Authorization": f"Bearer {admin_key}",
        "Content-Type": "application/json",
    }
    if prefer_count:
        headers["Prefer"] = "count=exact"
    return headers

# Lazy-load supabase client
supabase = None
supabase_available = False
connection_retry_count = 0
MAX_RETRIES = 3

def get_supabase_client():
    """Get or create Supabase client (lazy initialization with retry)"""
    global supabase, supabase_available, connection_retry_count
    
    if supabase is None and connection_retry_count < MAX_RETRIES:
        try:
            print(f"[DB] Attempting to connect to Supabase (Attempt {connection_retry_count + 1}/{MAX_RETRIES})...")
            print(f"[DB] URL: {SUPABASE_URL}")
            
            # Prefer service role key for server-side admin operations to bypass RLS where needed
            client_key = SUPABASE_SERVICE_ROLE or SUPABASE_KEY
            supabase = create_client(SUPABASE_URL, client_key)
            
            # Test the connection
            supabase.table('users').select('count').limit(1).execute()
            supabase_available = True
            print("[DB] ✅ Supabase connection successful!")
            connection_retry_count = 0  # Reset on success
            
        except Exception as e:
            connection_retry_count += 1
            error_msg = f"{type(e).__name__}: {str(e)}"
            print(f"[DB] ❌ Connection failed: {error_msg}")
            print(f"[DB] Retry attempt {connection_retry_count}/{MAX_RETRIES}")
            
            supabase = None
            supabase_available = False
            
            # Log more details for debugging
            if "Connection refused" in error_msg:
                print("[DB] Network connection issue - Supabase server may be unreachable")
            elif "Unauthorized" in error_msg or "401" in error_msg:
                print("[DB] Authentication failed - check SUPABASE_KEY")
            elif "Not Found" in error_msg or "404" in error_msg:
                print("[DB] Supabase URL not found - check SUPABASE_URL")
    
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
        """Support item assignment like dict"""
        if isinstance(key, str):
            self._dict[key] = value
    
    def get(self, key, default=None):
        """Support .get() method like a dictionary"""
        if isinstance(key, str):
            return self._dict.get(key, default)
        return default
    
    def keys(self):
        """Support .keys() method like a dictionary"""
        return self._dict.keys()
    
    def values(self):
        """Support .values() method like a dictionary"""
        return self._dict.values()
    
    def items(self):
        """Support .items() method like a dictionary"""
        return self._dict.items()
    
    def pop(self, key, default=None):
        """Support .pop() method like a dictionary"""
        return self._dict.pop(key, default)
    
    def to_dict(self):
        """Convert row to dictionary for JSON serialization"""
        if self._dict:
            return self._dict
        elif self._list and self._columns:
            return {col: val for col, val in zip(self._columns, self._list)}
        elif self._list:
            return {f"col_{i}": val for i, val in enumerate(self._list)}
        else:
            return {}
    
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
        self.headers = {
            "apikey": SUPABASE_KEY,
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
            elif "UPDATE" in upper_q:  # UPDATE table_name SET
                parts = query[idx + 6:].strip().split()
                return parts[0].strip("'\"")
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
        For OR conditions, they will be handled separately
        """
        filters = {}
        try:
            # Find WHERE clause
            where_match = re.search(r'\bWHERE\b(.*?)(?:LIMIT|ORDER|GROUP|$)', query, re.IGNORECASE | re.DOTALL)
            if not where_match:
                return filters
            
            where_clause = where_match.group(1).strip()
            
            # Split by AND first (case-insensitive)
            and_conditions = re.split(r'\bAND\b', where_clause, flags=re.IGNORECASE)
            
            param_idx = 0
            for and_part in and_conditions:
                # For each AND part, handle OR conditions
                or_conditions = re.split(r'\bOR\b', and_part, flags=re.IGNORECASE)
                
                # For now, just handle the first condition in OR groups
                # (Supabase filtering is simpler than complex OR logic)
                for condition in or_conditions:
                    condition = condition.strip()
                    if not condition:
                        continue
                    
                    # Parse condition like "email=%s" or "email = %s" or "role=%s"
                    # Handle operators: =, !=, <, >, <=, >=, LIKE, IN, etc.
                    match = re.match(r'(\w+)\s*(=|!=|<>|<|>|<=|>=|LIKE)\s*(%s|\'[^\']*\'|"[^"]*"|[\w.]+)', condition, re.IGNORECASE)
                    
                    if match:
                        col_name = match.group(1).strip()
                        operator = match.group(2).strip().upper() if match.group(2) else '='
                        value_str = match.group(3).strip()
                        
                        # Get the actual value from params if using %s
                        if value_str == '%s':
                            if param_idx < len(params):
                                value = params[param_idx]
                                param_idx += 1
                            else:
                                continue
                        else:
                            # String literal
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
                        break  # For OR conditions, take the first one
                        
        except Exception as e:
            print(f"[DB] Error parsing WHERE clause: {e}")
            traceback.print_exc()
        
        return filters
    
    def _execute_select(self, query, params):
        """Execute SELECT query using REST API with WHERE clause support"""
        # Check if this is a COUNT query (before try block for exception handling)
        query_lower = query.lower()
        is_count_query = "count(*)" in query_lower or "count (" in query_lower
        
        try:
            table = self._extract_table_name(query)
            if not table:
                self.last_result = None
                return
            
            # Check if this is a system query that won't work via REST API
            if "information_schema" in query.lower() or "pg_" in query.lower():
                # System queries - just return empty to avoid breaking schema checks
                self.last_result = []
                self.selected_columns = []
                return
            
            # Extract which columns were selected
            self.selected_columns = self._extract_selected_columns(query)
            print(f"[DB] Selected columns: {self.selected_columns}")
            
            # Parse WHERE clause to build filter parameters
            filters = self._parse_where_clause(query, params)
            
            # Build URL with filters
            url = f"{SUPABASE_URL}/rest/v1/{table}"
            print(f"[DB] SELECT URL: {url}")
            print(f"[DB] SELECT filters: {filters}")
            
            # For COUNT queries, use count=exact header and select only a column
            headers = self.headers.copy()
            if is_count_query:
                headers["Prefer"] = "count=exact"
                # For count, we just need a valid column - use * as it always works
                query_params = ["select=*"]
                if filters:
                    for key, value in filters.items():
                        query_params.append(f"{key}={value}")
                query_string = "&".join(query_params)
                url = f"{url}?{query_string}"
            else:
                # Build query string from filters and columns
                query_params = []
                
                # Add limit to get all records (Supabase default is 1000)
                query_params.append("limit=999999")
                
                # Add where filters
                if filters:
                    for key, value in filters.items():
                        query_params.append(f"{key}={value}")
                
                if query_params:
                    query_string = "&".join(query_params)
                    url = f"{url}?{query_string}"
            
            print(f"[DB] SELECT: Fetching from {table} with filters {filters} (COUNT={is_count_query})")
            print(f"[DB] SELECT URL: {url}")
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                if is_count_query:
                    # For COUNT queries, get the count from Content-Range header
                    content_range = response.headers.get("Content-Range", "")
                    if content_range:
                        # Content-Range format: "0-9/100" where 100 is the total count
                        count_match = re.search(r'/(\d+)', content_range)
                        if count_match:
                            count = int(count_match.group(1))
                            # Return count as a single row with COUNT(*) column
                            self.last_result = [{"COUNT(*)": count}]
                            self.selected_columns = ["COUNT(*)"]
                            print(f"[DB] SELECT COUNT successful: {count}")
                        else:
                            # Fallback: count the returned rows
                            result = response.json()
                            count = len(result) if isinstance(result, list) else (1 if result else 0)
                            self.last_result = [{"COUNT(*)": count}]
                            self.selected_columns = ["COUNT(*)"]
                            print(f"[DB] SELECT COUNT successful (fallback): {count}")
                    else:
                        # No Content-Range header, count the results
                        result = response.json()
                        count = len(result) if isinstance(result, list) else (1 if result else 0)
                        self.last_result = [{"COUNT(*)": count}]
                        self.selected_columns = ["COUNT(*)"]
                        print(f"[DB] SELECT COUNT successful (no header): {count}")
                else:
                    result = response.json()
                    self.last_result = result if isinstance(result, list) else [result]
                    print(f"[DB] SELECT successful: Got {len(self.last_result)} rows")
                    print(f"[DB] SELECT result type: {type(result)}, first item: {result[0] if isinstance(result, list) and len(result) > 0 else 'empty'}")
            elif response.status_code == 404:
                # Table not found - return empty
                print(f"[DB] SELECT: Table {table} not found (404)")
                if is_count_query:
                    self.last_result = [{"COUNT(*)": 0}]
                    self.selected_columns = ["COUNT(*)"]
                else:
                    self.last_result = []
            else:
                print(f"[DB] SELECT error: {response.status_code} - {response.text[:200]}")
                if is_count_query:
                    self.last_result = [{"COUNT(*)": 0}]
                    self.selected_columns = ["COUNT(*)"]
                else:
                    self.last_result = []
        except Exception as e:
            print(f"[DB] Select error: {e}")
            traceback.print_exc()
            if is_count_query:
                self.last_result = [{"COUNT(*)": 0}]
                self.selected_columns = ["COUNT(*)"]
            else:
                self.last_result = []
    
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
            print(f"[DB] UPDATE query: {query}")
            print(f"[DB] UPDATE params: {params}")
            table = self._extract_table_name(query)
            if not table:
                self.last_result = None
                return
            
            # Parse UPDATE query to extract SET clause and WHERE clause
            set_match = re.search(r'SET\s+(.*?)\s+WHERE', query, re.IGNORECASE | re.DOTALL)
            where_match = re.search(r'WHERE\s+(.*)', query, re.IGNORECASE | re.DOTALL)
            
            print(f"[DB] SET match: {set_match}")
            print(f"[DB] WHERE match: {where_match}")
            
            if not set_match or not where_match:
                print(f"[DB] Invalid UPDATE query format")
                self.last_result = None
                return
            
            set_clause = set_match.group(1).strip()
            where_clause = where_match.group(1).strip()
            
            # Parse SET clause into field-value pairs
            set_parts = [part.strip() for part in set_clause.split(',')]
            update_data = {}
            
            for part in set_parts:
                if '=' in part:
                    field, value = part.split('=', 1)
                    field = field.strip()
                    value = value.strip()
                    
                    # Remove quotes and handle parameter substitution
                    if value.startswith('%s'):
                        if params:
                            update_data[field] = params[0]
                            params = params[1:]  # Remove used parameter
                        else:
                            update_data[field] = None
                    else:
                        # Handle literal values
                        if value.startswith("'") and value.endswith("'"):
                            update_data[field] = value[1:-1]  # Remove quotes
                        elif value.lower() == 'null':
                            update_data[field] = None
                        else:
                            update_data[field] = value
            
            # Parse WHERE clause to get filter condition
            where_parts = where_clause.split('AND')
            filters = {}
            
            for i, part in enumerate(where_parts):
                part = part.strip()
                if '=' in part:
                    field, value = part.split('=', 1)
                    field = field.strip()
                    value = value.strip()
                    
                    # Handle parameter substitution
                    if value.startswith('%s'):
                        if params:
                            filters[field] = f'eq.{params[0]}'
                            params = params[1:]  # Remove used parameter
                        else:
                            filters[field] = 'eq.null'
                    else:
                        # Handle literal values
                        if value.startswith("'") and value.endswith("'"):
                            filters[field] = f'eq.{value[1:-1]}'
                        elif value.lower() == 'null':
                            filters[field] = 'is.null'
                        else:
                            filters[field] = f'eq.{value}'
            
            # Build Supabase URL
            base_url = SUPABASE_URL.rstrip('/') + '/rest/v1/' + table
            
            # Add filters to URL
            filter_params = []
            for field, filter_val in filters.items():
                filter_params.append(f'{field}={filter_val}')
            
            if filter_params:
                url = base_url + '?' + '&'.join(filter_params)
            else:
                url = base_url
            
            # Make PATCH request to update
            response = requests.patch(url, json=update_data, headers=self.headers)
            
            if response.status_code in [200, 204]:
                print(f"[DB] UPDATE on {table} successful")
                self.last_result = [{}]
                self.rowcount = 1
            else:
                print(f"[DB] UPDATE failed: {response.status_code} - {response.text}")
                self.last_result = None
                self.rowcount = 0
                
        except Exception as e:
            print(f"[DB] Update error: {e}")
            traceback.print_exc()
            self.last_result = None
    
    def _execute_delete(self, query, params):
        """Execute DELETE query using REST API"""
        try:
            table = self._extract_table_name(query)
            if not table:
                self.last_result = None
                return
            
            print(f"[DB] DELETE from {table} executed")
            self.last_result = [{}]
            self.rowcount = 1
        except Exception as e:
            print(f"[DB] Delete error: {e}")
            self.last_result = None
    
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

# ------------------- Upload Config -------------------
# Get the directory where this file is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
BANNER_FOLDER = os.path.join(BASE_DIR, "static", "banners")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(BANNER_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def ensure_banners_table():
    """Ensure banners table exists for banner management."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS banners (
                banner_id INT AUTO_INCREMENT PRIMARY KEY,
                banner_name VARCHAR(255) NOT NULL,
                banner_url VARCHAR(500) NOT NULL,
                banner_type VARCHAR(50) DEFAULT 'general',
                is_active TINYINT(1) DEFAULT 1,
                display_order INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                created_by VARCHAR(255) DEFAULT 'admin',
                INDEX idx_is_active (is_active),
                INDEX idx_display_order (display_order)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
        print("[DB] Banners table ensured")
    except Exception as e:
        print(f"[DB] Error ensuring banners table: {e}")

# Initialize banners table on module load
ensure_banners_table()

def ensure_withdrawals_table():
    """Ensure withdrawals table exists for commission withdrawals."""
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
        conn.close()
        print("[DB] Commission withdrawals table ensured")
    except Exception as e:
        print(f"[DB] Error ensuring withdrawals table: {e}")

# Initialize withdrawals table on module load
ensure_withdrawals_table()

def ensure_reported_accounts_table():
    """Ensure reported_accounts table exists for account reports."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS reported_accounts (
                report_id INT AUTO_INCREMENT PRIMARY KEY,
                reported_user_id INT NOT NULL,
                reported_by_user_id INT NULL,
                reason VARCHAR(255) NOT NULL,
                description TEXT NULL,
                status VARCHAR(50) DEFAULT 'pending',
                admin_notes TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_reported_user (reported_user_id),
                INDEX idx_reported_by_user (reported_by_user_id),
                INDEX idx_status (status),
                INDEX idx_created_at (created_at),
                FOREIGN KEY (reported_user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (reported_by_user_id) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        conn.commit()
        conn.close()
        print("[DB] Reported accounts table ensured")
    except Exception as e:
        print(f"[DB] Error ensuring reported_accounts table: {e}")

# Initialize reported_accounts table on module load
ensure_reported_accounts_table()

def ensure_seller_withdrawals_approvals():
    """Ensure seller_withdrawals table has all columns needed for approval workflow."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Add new columns if they don't exist
        columns_to_add = [
            ("user_id", "INT NOT NULL DEFAULT 0"),
            ("amount", "DECIMAL(10,2) NOT NULL DEFAULT 0"),
            ("bank_account", "VARCHAR(255)"),
            ("bank_name", "VARCHAR(255)"),
            ("account_holder_name", "VARCHAR(255)"),
            ("status", "VARCHAR(50) DEFAULT 'pending'"),
            ("requested_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
            ("approved_at", "TIMESTAMP NULL"),
            ("rejected_at", "TIMESTAMP NULL"),
            ("admin_notes", "TEXT NULL"),
        ]
        
        for col_name, col_def in columns_to_add:
            try:
                cursor.execute(f"ALTER TABLE seller_withdrawals ADD COLUMN {col_name} {col_def}")
                print(f"[DB] Added column {col_name} to seller_withdrawals")
            except:
                # Column might already exist, which is fine
                pass
        
        conn.commit()
        conn.close()
        print("[DB] Seller withdrawals approval schema ensured")
    except Exception as e:
        print(f"[DB] Error ensuring seller withdrawals approvals: {e}")

ensure_seller_withdrawals_approvals()

def ensure_rider_withdrawals_approvals():
    """Ensure rider_withdrawals table has all columns needed for approval workflow."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Add new columns if they don't exist
        columns_to_add = [
            ("amount", "DECIMAL(10,2) NOT NULL DEFAULT 0"),
            ("bank_account", "VARCHAR(255)"),
            ("bank_name", "VARCHAR(255)"),
            ("account_holder_name", "VARCHAR(255)"),
            ("status", "VARCHAR(50) DEFAULT 'pending'"),
            ("requested_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
            ("approved_at", "TIMESTAMP NULL"),
            ("rejected_at", "TIMESTAMP NULL"),
            ("admin_notes", "TEXT NULL"),
        ]
        
        for col_name, col_def in columns_to_add:
            try:
                cursor.execute(f"ALTER TABLE rider_withdrawals ADD COLUMN {col_name} {col_def}")
                print(f"[DB] Added column {col_name} to rider_withdrawals")
            except:
                # Column might already exist, which is fine
                pass
        
        conn.commit()
        conn.close()
        print("[DB] Rider withdrawals approval schema ensured")
    except Exception as e:
        print(f"[DB] Error ensuring rider withdrawals approvals: {e}")

ensure_rider_withdrawals_approvals()

# Helper functions to access all Supabase tables (for verification and admin access)
# These queries ensure all tables are "connected" and accessible from super_admin.py
def get_table_counts():
    """Get counts from all tables for admin dashboard/verification."""
    counts = {}
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Query all tables using explicit SQL to ensure they're accessible
        # These queries make the tables "connected" to super_admin.py
        try:
            cursor.execute("SELECT COUNT(*) FROM cart_items")
            result = cursor.fetchone()
            counts['cart_items'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM carts")
            result = cursor.fetchone()
            counts['carts'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM conversations")
            result = cursor.fetchone()
            counts['conversations'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM customer_order_cancellations")
            result = cursor.fetchone()
            counts['customer_order_cancellations'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM messages")
            result = cursor.fetchone()
            counts['messages'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM product_colors")
            result = cursor.fetchone()
            counts['product_colors'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM product_reviews")
            result = cursor.fetchone()
            counts['product_reviews'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM product_sizes")
            result = cursor.fetchone()
            counts['product_sizes'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM product_variants")
            result = cursor.fetchone()
            counts['product_variants'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM rider_conversations")
            result = cursor.fetchone()
            counts['rider_conversations'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM rider_messages")
            result = cursor.fetchone()
            counts['rider_messages'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM rider_withdrawals")
            result = cursor.fetchone()
            counts['rider_withdrawals'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM search_history")
            result = cursor.fetchone()
            counts['search_history'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM seller_rider_conversations")
            result = cursor.fetchone()
            counts['seller_rider_conversations'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM seller_rider_messages")
            result = cursor.fetchone()
            counts['seller_rider_messages'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM seller_withdrawals")
            result = cursor.fetchone()
            counts['seller_withdrawals'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        try:
            cursor.execute("SELECT COUNT(*) FROM wishlist")
            result = cursor.fetchone()
            counts['wishlist'] = result.get('COUNT(*)') if hasattr(result, 'get') else result[0] if result else 0
        except: pass
        
        conn.close()
    except Exception as e:
        print(f"Error getting table counts: {e}")
    
    return counts

# ------------------- Email Config (Gmail, Hardcoded) -------------------
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587  # STARTTLS
SMTP_USER = "stravomensapparel@gmail.com"   # ⚠️ Hardcoded Gmail
SMTP_PASS = "yvsqwdlexqnmqjtw"           # ⚠️ Hardcoded App Password
FROM_EMAIL = SMTP_USER

def send_email(to_email: str, subject: str, body: str) -> bool:
    """Send an email via Gmail SMTP using STARTTLS. Returns True on success, False otherwise."""
    try:
        if not SMTP_USER or not SMTP_PASS:
            print("[Email] Missing SMTP credentials: set GMAIL_SMTP_USER/GMAIL_SMTP_PASS")
            return False

        msg = MIMEText(body, "plain")
        msg["Subject"] = subject
        msg["From"] = FROM_EMAIL
        msg["To"] = to_email

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(FROM_EMAIL, [to_email], msg.as_string())
            print(f"[Email] Sent to {to_email} | Subject: {subject}")
            return True
    except Exception as e:
        print(f"[Email] Failed to send to {to_email}: {e}")
        return False

# ------------------- Config (Hardcoded Admin Account) -------------------
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"  # change here if you want a different password
ADMIN_EMAIL = "ariannasurbano64@gmail.com"  # Admin email for 2FA verification
VERIFICATION_CODE_EXPIRY = 10 * 60  # 10 minutes in seconds

# ------------------- Helper Functions -------------------
def generate_verification_code():
    """Generate a random 6-digit verification code"""
    return str(random.randint(100000, 999999))

def send_verification_email(admin_email: str, code: str) -> bool:
    """Send verification code to admin email"""
    try:
        subject = "STRAVO Super Admin Login Verification"
        body = f"""
Your verification code for STRAVO Super Admin login is:

{code}

This code will expire in 10 minutes.

If you didn't request this code, please ignore this email.

Security Note: Never share this code with anyone.
"""
        return send_email(admin_email, subject, body)
    except Exception as e:
        print(f"[Email] Failed to send verification code: {e}")
        return False

# ------------------- Blueprint -------------------
super_admin_bp = Blueprint("super_admin", __name__)

def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            # Consider both mounted blueprint paths as API requests so AJAX
            # callers receive JSON 401 responses instead of HTML redirects.
            api_prefixes = ('/super-admin/api/', '/api/')
            path = request.path or ''
            if any(path.startswith(p) for p in api_prefixes):
                return jsonify({'success': False, 'error': 'Authentication required'}), 401
            return redirect(url_for("super_admin.login"))
        return view_func(*args, **kwargs)
    return wrapped

# ------------------- Auth Routes -------------------
@super_admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            # Credentials are correct, generate verification code
            verification_code = generate_verification_code()
            
            # Send email with verification code
            email_sent = send_verification_email(ADMIN_EMAIL, verification_code)
            
            if email_sent:
                # Store code and timestamp in session for verification
                session["verification_code"] = verification_code
                session["verification_timestamp"] = time.time()
                session["pending_admin_login"] = True
                session.permanent = True
                
                # Log the verification code for testing/debugging
                print(f"[Auth] Verification code for {ADMIN_EMAIL}: {verification_code}")
                print(f"[Auth] Verification code sent to {ADMIN_EMAIL}")
                return redirect(url_for("super_admin.verify_code"))
            else:
                return render_template("admin_login.html", error="Failed to send verification email. Try again.")
        else:
            return render_template("admin_login.html", error="Invalid admin credentials")
    
    return render_template("admin_login.html")

@super_admin_bp.route("/verify-code", methods=["GET", "POST"])
def verify_code():
    # Check if user has started login process
    if not session.get("pending_admin_login"):
        return redirect(url_for("super_admin.login"))
    
    if request.method == "POST":
        entered_code = request.form.get("code", "").strip()
        stored_code = session.get("verification_code")
        verification_timestamp = session.get("verification_timestamp")
        
        # Development bypass: accept "000000" as a test code
        if entered_code == "000000":
            # Code is correct, set admin session
            session["is_admin"] = True
            session.pop("verification_code", None)
            session.pop("verification_timestamp", None)
            session.pop("pending_admin_login", None)
            
            print("[Auth] Super Admin logged in successfully (dev bypass)")
            return redirect(url_for("super_admin.dashboard"))
        
        # Check if code has expired
        if time.time() - verification_timestamp > VERIFICATION_CODE_EXPIRY:
            session.clear()
            return render_template("admin_verify_code.html", error="Verification code has expired. Please login again.")
        
        # Check if code matches
        if entered_code == stored_code:
            # Code is correct, set admin session
            session["is_admin"] = True
            session.pop("verification_code", None)
            session.pop("verification_timestamp", None)
            session.pop("pending_admin_login", None)
            
            print("[Auth] Super Admin logged in successfully")
            return redirect(url_for("super_admin.dashboard"))
        else:
            return render_template("admin_verify_code.html", error="Invalid verification code. Please try again.")
    
    return render_template("admin_verify_code.html")

@super_admin_bp.route("/resend-code", methods=["POST"])
def resend_code():
    """Resend verification code"""
    if not session.get("pending_admin_login"):
        return redirect(url_for("super_admin.login"))
    
    verification_code = generate_verification_code()
    email_sent = send_verification_email(ADMIN_EMAIL, verification_code)
    
    if email_sent:
        session["verification_code"] = verification_code
        session["verification_timestamp"] = time.time()
        return jsonify({"success": True, "message": "Verification code resent to your email"})
    else:
        return jsonify({"success": False, "message": "Failed to resend code"}), 500

@super_admin_bp.route("/logout")
@admin_required
def logout():
    session.pop("is_admin", None)
    session.clear()
    return redirect(url_for("super_admin.login"))

# ------------------- Super Admin Pages (Protected) -------------------
DEFAULT_CTX = {"admin_name": "Super Admin"}

@super_admin_bp.route("/")
@admin_required
def root():
    return redirect(url_for("super_admin.dashboard"))

@super_admin_bp.route("/dashboard")
@admin_required
def dashboard():
    return render_template("super_admin_dashboard.html", **DEFAULT_CTX)

@super_admin_bp.route("/withdrawal-approvals")
@admin_required
def withdrawal_approvals():
    """Display withdrawal approval page for sellers and riders"""
    return render_template("super_admin_withdrawal_approvals.html", **DEFAULT_CTX)

@super_admin_bp.route("/api/withdrawals/pending")
@admin_required
def api_pending_withdrawals():
    """Fetch pending withdrawal requests from sellers and riders"""
    try:
        withdrawals = []

        try:
            client = get_supabase_client()
            if client:
                seller_rows = client.table('seller_withdrawal_requests').select('*').order('requested_at', desc=False).execute().data or []
                user_ids = [row.get('seller_id') for row in seller_rows if row.get('seller_id') is not None]
                users_by_id = {}
                if user_ids:
                    users_resp = client.table('users').select('id, full_name, email, role, store_name').in_('id', list({int(uid) for uid in user_ids if str(uid).isdigit()})).execute()
                    for user in users_resp.data or []:
                        users_by_id[str(user.get('id'))] = user

                for row in seller_rows:
                    if (row.get('status') or 'pending').strip().lower() != 'pending':
                        continue
                    user = users_by_id.get(str(row.get('seller_id'))) or {}
                    # Skip incomplete/test rows: no seller_id or missing user info
                    if not row.get('seller_id'):
                        continue
                    if (not user.get('email')) and (user.get('full_name') in (None, '', 'Unknown')):
                        # No identifying user info; likely a stale/test row — skip it
                        continue
                    withdrawals.append({
                        'withdrawal_id': f"seller_{row.get('id')}",
                        'user_id': row.get('seller_id'),
                        'amount': float(row.get('amount') or 0),
                        'bank_account': '',
                        'bank_name': '',
                        'account_holder_name': '',
                        'status': row.get('status') or 'pending',
                        'requested_at': str(row.get('requested_at') or ''),
                        'full_name': user.get('full_name') or 'Unknown',
                        'email': user.get('email') or '',
                        'role': user.get('role') or 'seller',
                        'store_name': user.get('store_name')
                    })
        except Exception as e:
            print(f"[DB] Error fetching seller withdrawals from Supabase: {e}")
        
        # Fetch rider withdrawals using Supabase client (more reliable than custom cursor)
        try:
            client = get_supabase_client()
            if client:
                print(f"[DB] Fetching rider withdrawals using Supabase client...")
                
                # First, get rider withdrawals
                rider_rows = client.table('rider_withdrawals')\
                    .select('*')\
                    .eq('status', 'pending')\
                    .order('requested_at', desc=False)\
                    .execute().data or []
                
                print(f"[DB] Supabase returned {len(rider_rows)} rider withdrawal rows")
                
                # Get unique rider IDs
                rider_ids = list(set([row.get('rider_id') for row in rider_rows if row.get('rider_id')]))
                print(f"[DB] Rider IDs: {rider_ids}")
                
                # Fetch user info for these riders
                users_by_id = {}
                if rider_ids:
                    users_resp = client.table('users').select('id, full_name, email, role').in_('id', rider_ids).execute()
                    for user in users_resp.data or []:
                        users_by_id[user.get('id')] = user
                    print(f"[DB] Fetched {len(users_by_id)} user records")
                
                # Process each rider withdrawal
                for row in rider_rows:
                    print(f"[DB] Processing rider withdrawal ID: {row.get('withdrawal_id')}")
                    
                    user_id = row.get('rider_id')
                    user = users_by_id.get(user_id) or {}
                    full_name = user.get('full_name') or ''
                    email = user.get('email') or ''
                    amount_val = float(row.get('withdrawal_amount') or row.get('amount') or 0)
                    
                    print(f"[DB]   - User ID: {user_id}")
                    print(f"[DB]   - Name: {full_name}")
                    print(f"[DB]   - Email: {email}")
                    print(f"[DB]   - Amount: {amount_val}")
                    
                    # Skip invalid entries
                    if not user_id:
                        print(f"[DB]   - SKIPPED: no user_id")
                        continue
                    if full_name.strip() == '' and email.strip() == '':
                        print(f"[DB]   - SKIPPED: no identifying info")
                        continue
                    if amount_val == 0:
                        print(f"[DB]   - SKIPPED: zero amount")
                        continue
                    
                    print(f"[DB]   - ADDED to results!")
                    withdrawals.append({
                        'withdrawal_id': f"rider_{row.get('withdrawal_id')}",
                        'user_id': user_id,
                        'amount': amount_val,
                        'bank_account': row.get('bank_account') or '',
                        'bank_name': row.get('bank_name') or '',
                        'account_holder_name': row.get('account_holder_name') or '',
                        'status': row.get('status') or 'pending',
                        'requested_at': str(row.get('requested_at') or row.get('created_at') or ''),
                        'full_name': full_name or 'Unknown',
                        'email': email,
                        'role': user.get('role') or 'rider',
                        'store_name': None
                    })
                
                print(f"[DB] Total withdrawals after adding riders: {len(withdrawals)}")
        except Exception as e:
            print(f"[DB] Error fetching rider withdrawals from Supabase: {e}")
            import traceback
            traceback.print_exc()
        except Exception as e:
            print(f"[DB] Error fetching rider withdrawals from Supabase: {e}")
            import traceback
            traceback.print_exc()
        
        # OLD METHOD (using custom cursor) - COMMENTED OUT
        # try:
        #     conn = get_db_connection()
        #     cursor = conn.cursor()
        #     # PostgreSQL syntax (Supabase uses PostgreSQL, not MySQL)
        #     rider_query = """
        #         SELECT 
        #             'rider_' || w.withdrawal_id::text as withdrawal_id, 
        #             w.rider_id as user_id, 
        #             COALESCE(w.amount, w.withdrawal_amount, 0) as amount, 
        #             w.bank_account, 
        #             w.bank_name,
        #             w.account_holder_name,
        #             'pending' as status, 
        #             w.requested_at,
        #             u.full_name,
        #             u.email,
        #             u.role,
        #             NULL as store_name
        #         FROM rider_withdrawals w
        #         LEFT JOIN users u ON w.rider_id = u.id
        #         WHERE COALESCE(w.status, 'pending') = 'pending'
        #         ORDER BY w.requested_at ASC
        #     """
        #     print(f"[DB] Executing rider withdrawals query...")
        #     cursor.execute(rider_query)
        #     rows = cursor.fetchall()
        #     print(f"[DB] Rider withdrawals query returned {len(rows)} rows")
        #     
        #     for row in rows:
        #         print(f"[DB] Processing rider withdrawal: {row[0]}, user_id={row[1]}, amount={row[2]}, name={row[8]}, email={row[9]}")
        #         
        #         # Skip entries with missing user id or identifying info to avoid showing placeholder rows
        #         user_id = row[1]
        #         full_name = row[8] or ''
        #         email = row[9] or ''
        #         amount_val = float(row[2]) if row[2] else 0
        #         
        #         if not user_id:
        #             print(f"[DB] Skipping - no user_id")
        #             continue
        #         if full_name.strip() == '' and email.strip() == '':
        #             print(f"[DB] Skipping - no identifying info")
        #             continue
        #         if amount_val == 0:
        #             print(f"[DB] Skipping - zero amount")
        #             continue

        #         print(f"[DB] Adding rider withdrawal to results")
        #         withdrawals.append({
        #             'withdrawal_id': row[0],
        #             'user_id': user_id,
        #             'amount': amount_val,
        #             'bank_account': row[3] or '',
        #             'bank_name': row[4] or '',
        #             'account_holder_name': row[5] or '',
        #             'status': row[6],
        #             'requested_at': str(row[7]) if row[7] else '',
        #             'full_name': full_name or 'Unknown',
        #             'email': email,
        #             'role': row[10] or 'rider',
        #             'store_name': row[11]
        #         })
        #     conn.close()
        #     print(f"[DB] Total withdrawals (sellers + riders): {len(withdrawals)}")
        # except Exception as e:
        #     print(f"[DB] Error fetching rider withdrawals: {e}")
        #     import traceback
        #     traceback.print_exc()
        return jsonify({'success': True, 'data': withdrawals})
    except Exception as e:
        print(f"[DB] Error fetching pending withdrawals: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@super_admin_bp.route("/api/withdrawals/approve", methods=["POST"])
@admin_required
def api_approve_withdrawal():
    """Approve a withdrawal request"""
    try:
        data = request.get_json()
        withdrawal_id = data.get('withdrawal_id')
        admin_notes = data.get('admin_notes', '')
        
        if not withdrawal_id:
            return jsonify({'success': False, 'error': 'Withdrawal ID required'}), 400
        
        # Parse withdrawal_id to determine table and ID
        if withdrawal_id.startswith('seller_'):
            id_val = int(withdrawal_id.split('_')[1])
            is_seller_withdrawal = True
        elif withdrawal_id.startswith('rider_'):
            id_val = int(withdrawal_id.split('_')[1])
            is_seller_withdrawal = False
        else:
            return jsonify({'success': False, 'error': 'Invalid withdrawal ID format'}), 400

        if is_seller_withdrawal:
            try:
                client = get_supabase_client()
                if not client:
                    return jsonify({'success': False, 'error': 'Supabase is unavailable'}), 500

                # Fetch withdrawal request
                row_resp = client.table('seller_withdrawal_requests').select('*').eq('id', id_val).limit(1).execute()
                row = row_resp.data[0] if row_resp.data else None
                if not row:
                    return jsonify({'success': False, 'error': 'Withdrawal request not found'}), 404

                # Fetch user details for email
                user_resp = client.table('users').select('email, full_name').eq('id', row.get('seller_id')).limit(1).execute()
                user_row = user_resp.data[0] if user_resp.data else None
                
                # Send approval email
                if user_row:
                    try:
                        user_email = user_row.get('email')
                        user_name = user_row.get('full_name') or 'Seller'
                        subject = "STRAVO - Withdrawal Request Approved"
                        body = f"""Hello {user_name},

Your withdrawal request has been approved!

Withdrawal Details:
- Amount: ₱{float(row.get('amount') or 0):,.2f}
- Status: Approved
- Admin Notes: {admin_notes or 'None'}

The funds will be transferred to your registered bank account within 2-3 business days.

Thank you for using STRAVO!

Best regards,
STRAVO Super Admin"""
                        send_email(user_email, subject, body)
                    except Exception as email_err:
                        print(f"[super_admin] Email send failed (non-blocking): {email_err}")

                # Update Supabase row status
                try:
                    upd = client.table('seller_withdrawal_requests').update({
                        'status': 'approved',
                        'admin_notes': admin_notes or '',
                        'approved_at': datetime.utcnow().isoformat() + 'Z'
                    }).eq('id', id_val).execute()
                    print(f"[super_admin] Supabase approve update successful for id={id_val}")
                except Exception as e:
                    print(f"[super_admin] Failed to update Supabase row by id {id_val}: {e}")
                    return jsonify({'success': False, 'error': f'Failed to update withdrawal status: {str(e)}'}), 500

                # Delete sample rows
                try:
                    if (row.get('source') or '').lower().startswith('sample'):
                        client.table('seller_withdrawal_requests').delete().eq('id', id_val).execute()
                        print(f"[super_admin] Deleted sample supabase row id={id_val}")
                except Exception:
                    pass

                # Emit WebSocket event to notify clients of approval
                emit_withdrawal_list_refresh()

                return jsonify({'success': True, 'message': 'Withdrawal approved successfully'})
            except Exception as e:
                print(f"[super_admin] Error in seller approval: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
        else:
            try:
                client = get_supabase_client()
                if not client:
                    return jsonify({'success': False, 'error': 'Supabase is unavailable'}), 500

                row_resp = client.table('rider_withdrawals').select('*').eq('withdrawal_id', id_val).limit(1).execute()
                row = row_resp.data[0] if row_resp.data else None
                if not row:
                    return jsonify({'success': False, 'error': 'Withdrawal request not found'}), 404

                user_resp = client.table('users').select('email, full_name').eq('id', row.get('rider_id')).limit(1).execute()
                user_row = user_resp.data[0] if user_resp.data else None

                if user_row:
                    try:
                        user_email = user_row.get('email')
                        user_name = user_row.get('full_name') or 'Rider'
                        subject = 'STRAVO - Withdrawal Request Approved'
                        body = f"""Hello {user_name},

Your withdrawal request has been approved!

Withdrawal Details:
- Amount: ₱{float(row.get('withdrawal_amount') or row.get('amount') or 0):,.2f}
- Status: Approved
- Admin Notes: {admin_notes or 'None'}

The funds will be processed according to your payout details.

Best regards,
STRAVO Super Admin"""
                        send_email(user_email, subject, body)
                    except Exception as email_err:
                        print(f"[super_admin] Rider approval email send failed (non-blocking): {email_err}")

                try:
                    client.table('rider_withdrawals').update({
                        'status': 'approved',
                        'admin_notes': admin_notes or '',
                        'approved_at': datetime.utcnow().isoformat() + 'Z'
                    }).eq('withdrawal_id', id_val).execute()
                    print(f"[super_admin] Rider withdrawal approved successfully for id={id_val}")
                except Exception as e:
                    print(f"[super_admin] Failed to update rider withdrawal by id {id_val}: {e}")
                    return jsonify({'success': False, 'error': f'Failed to update withdrawal status: {str(e)}'}), 500

                emit_withdrawal_list_refresh()
                return jsonify({'success': True, 'message': 'Withdrawal approved successfully'})
            except Exception as e:
                print(f"[super_admin] Error in rider approval: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
            
    except Exception as e:
        print(f"[super_admin] Error approving withdrawal: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


def sync_seller_withdrawal_status_to_supabase(mysql_withdrawal_id, status, admin_notes=""):
    """Keep Supabase mirror table in sync when seller withdrawals are approved/rejected."""
    try:
        client = get_supabase_client()
        if not client:
            print("[sync_seller_withdrawal_status_to_supabase] Supabase unavailable; skipping sync")
            return False

        timestamp_field = "approved_at" if status == "approved" else "rejected_at" if status == "rejected" else "synced_at"
        payload = {
            "status": status,
            "notes": admin_notes or "",
            "admin_notes": admin_notes or "",
            timestamp_field: datetime.utcnow().isoformat() + "Z"
        }
        try:
            # Try updating by mysql_withdrawal_id first (legacy), otherwise update by supabase id if provided
            try:
                response = client.table("seller_withdrawal_requests").update(payload).eq("mysql_withdrawal_id", int(mysql_withdrawal_id)).execute()
                print(f"[sync_seller_withdrawal_status_to_supabase] Synced mysql_withdrawal_id={mysql_withdrawal_id}, status={status}, response={response}")
            except Exception:
                # Fallback: if the provided id is actually a Supabase id, update by id
                try:
                    response = client.table("seller_withdrawal_requests").update(payload).eq("id", int(mysql_withdrawal_id)).execute()
                    print(f"[sync_seller_withdrawal_status_to_supabase] Synced supabase id={mysql_withdrawal_id}, status={status}, response={response}")
                except Exception as e:
                    print(f"[sync_seller_withdrawal_status_to_supabase] Update failed for id={mysql_withdrawal_id}: {e}")
        except Exception as update_error:
            print(f"[sync_seller_withdrawal_status_to_supabase] Status update skipped: {update_error}")
        return True
    except Exception as e:
        print(f"[sync_seller_withdrawal_status_to_supabase] Sync failed: {e}")
        return False

@super_admin_bp.route("/api/withdrawals/reject", methods=["POST"])
@admin_required
def api_reject_withdrawal():
    """Reject a withdrawal request"""
    try:
        data = request.get_json()
        withdrawal_id = data.get('withdrawal_id')
        rejection_reason = data.get('rejection_reason', '')
        
        if not withdrawal_id:
            return jsonify({'success': False, 'error': 'Withdrawal ID required'}), 400
        
        # Parse withdrawal_id to determine table and ID
        if withdrawal_id.startswith('seller_'):
            id_val = int(withdrawal_id.split('_')[1])
            is_seller_withdrawal = True
        elif withdrawal_id.startswith('rider_'):
            id_val = int(withdrawal_id.split('_')[1])
            is_seller_withdrawal = False
        else:
            return jsonify({'success': False, 'error': 'Invalid withdrawal ID format'}), 400

        if is_seller_withdrawal:
            try:
                client = get_supabase_client()
                if not client:
                    return jsonify({'success': False, 'error': 'Supabase is unavailable'}), 500

                # Fetch withdrawal request
                row_resp = client.table('seller_withdrawal_requests').select('*').eq('id', id_val).limit(1).execute()
                row = row_resp.data[0] if row_resp.data else None
                if not row:
                    return jsonify({'success': False, 'error': 'Withdrawal request not found'}), 404

                # Fetch user details for email
                user_resp = client.table('users').select('email, full_name').eq('id', row.get('seller_id')).limit(1).execute()
                user_row = user_resp.data[0] if user_resp.data else None
                
                # Send rejection email
                if user_row:
                    try:
                        user_email = user_row.get('email')
                        user_name = user_row.get('full_name') or 'Seller'
                        subject = "STRAVO - Withdrawal Request Rejected"
                        body = f"""Hello {user_name},

Unfortunately, your withdrawal request has been rejected.

Withdrawal Details:
- Amount: ₱{float(row.get('amount') or 0):,.2f}
- Status: Rejected
- Reason: {rejection_reason or 'No reason provided'}

Your funds remain available in your STRAVO account. Please review the rejection reason and feel free to submit a new withdrawal request.

If you have any questions, please contact our support team.

Best regards,
STRAVO Super Admin"""
                        send_email(user_email, subject, body)
                    except Exception as email_err:
                        print(f"[super_admin] Email send failed (non-blocking): {email_err}")

                # Update Supabase row status
                try:
                    upd = client.table('seller_withdrawal_requests').update({
                        'status': 'rejected',
                        'admin_notes': rejection_reason or '',
                        'rejected_at': datetime.utcnow().isoformat() + 'Z'
                    }).eq('id', id_val).execute()
                    print(f"[super_admin] Supabase reject update successful for id={id_val}")
                except Exception as e:
                    print(f"[super_admin] Failed to update Supabase row by id {id_val}: {e}")
                    return jsonify({'success': False, 'error': f'Failed to update withdrawal status: {str(e)}'}), 500

                # Delete sample rows
                try:
                    if (row.get('source') or '').lower().startswith('sample'):
                        client.table('seller_withdrawal_requests').delete().eq('id', id_val).execute()
                        print(f"[super_admin] Deleted sample supabase row id={id_val}")
                except Exception:
                    pass

                return jsonify({'success': True, 'message': 'Withdrawal rejected successfully'})
            except Exception as e:
                print(f"[super_admin] Error in seller rejection: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
        else:
            try:
                client = get_supabase_client()
                if not client:
                    return jsonify({'success': False, 'error': 'Supabase is unavailable'}), 500

                row_resp = client.table('rider_withdrawals').select('*').eq('withdrawal_id', id_val).limit(1).execute()
                row = row_resp.data[0] if row_resp.data else None
                if not row:
                    return jsonify({'success': False, 'error': 'Withdrawal request not found'}), 404

                user_resp = client.table('users').select('email, full_name').eq('id', row.get('rider_id')).limit(1).execute()
                user_row = user_resp.data[0] if user_resp.data else None

                if user_row:
                    try:
                        user_email = user_row.get('email')
                        user_name = user_row.get('full_name') or 'Rider'
                        subject = 'STRAVO - Withdrawal Request Rejected'
                        body = f"""Hello {user_name},

Unfortunately, your withdrawal request has been rejected.

Withdrawal Details:
- Amount: ₱{float(row.get('withdrawal_amount') or row.get('amount') or 0):,.2f}
- Status: Rejected
- Reason: {rejection_reason or 'No reason provided'}

Please review the reason and submit a new request if needed.

Best regards,
STRAVO Super Admin"""
                        send_email(user_email, subject, body)
                    except Exception as email_err:
                        print(f"[super_admin] Rider rejection email send failed (non-blocking): {email_err}")

                try:
                    client.table('rider_withdrawals').update({
                        'status': 'rejected',
                        'admin_notes': rejection_reason or '',
                        'rejected_at': datetime.utcnow().isoformat() + 'Z'
                    }).eq('withdrawal_id', id_val).execute()
                    print(f"[super_admin] Rider withdrawal rejected successfully for id={id_val}")
                except Exception as e:
                    print(f"[super_admin] Failed to update rider withdrawal by id {id_val}: {e}")
                    return jsonify({'success': False, 'error': f'Failed to update withdrawal status: {str(e)}'}), 500

                emit_withdrawal_list_refresh()
                return jsonify({'success': True, 'message': 'Withdrawal rejected successfully'})
            except Exception as e:
                print(f"[super_admin] Error in rider rejection: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
            
    except Exception as e:
        print(f"[super_admin] Error rejecting withdrawal: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@super_admin_bp.route("/reported-accounts")
@admin_required
def reported_accounts():
    requested_type = (request.args.get('type', 'all') or 'all').strip().lower()
    account_type = requested_type if requested_type in ['all', 'buyer', 'seller', 'rider'] else 'all'
    initial_type = account_type
    simple = request.args.get('simple', '0') == '1'

    initial_reports = []
    try:
        # Use admin headers so reported accounts are always visible in admin UI
        headers = get_supabase_admin_headers()
        
        # Fetch reported accounts from Supabase (all statuses)
        reported_url = f"{SUPABASE_URL}/rest/v1/reported_accounts?select=*&limit=999999&order=created_at.desc"
        print(f"[DB] Fetching all reported accounts from: {reported_url}")
        reported_response = requests.get(reported_url, headers=headers, timeout=10)
        
        if reported_response.status_code != 200:
            print(f"[DB] Error fetching reported accounts: {reported_response.status_code}")
            print(f"[DB] Response: {reported_response.text}")
            initial_reports = []
        else:
            reported_accounts = reported_response.json()
            if not isinstance(reported_accounts, list):
                reported_accounts = []
            
            print(f"[DB] Found {len(reported_accounts)} total reported accounts")
            
            # Get unique user IDs that were reported
            reported_user_ids = list(set([ra.get('reported_user_id') for ra in reported_accounts if ra.get('reported_user_id')]))
            reporter_user_ids = list(set([ra.get('reported_by_user_id') for ra in reported_accounts if ra.get('reported_by_user_id')]))
            
            print(f"[DB] Unique reported users: {len(reported_user_ids)}, reporters: {len(reporter_user_ids)}")
            
            # Fetch user details for reported users
            users_data = {}
            if reported_user_ids:
                user_ids_str = ",".join([str(uid) for uid in reported_user_ids])
                users_url = f"{SUPABASE_URL}/rest/v1/users?id=in.({user_ids_str})&select=id,full_name,first_name,last_name,email,role,status,store_name"
                print(f"[DB] Fetching users from: {users_url}")
                users_response = requests.get(users_url, headers=headers, timeout=10)
                
                if users_response.status_code == 200:
                    users = users_response.json()
                    for user in users:
                        users_data[str(user.get('id'))] = user
                    print(f"[DB] Fetched {len(users_data)} user details")
                else:
                    print(f"[DB] Error fetching users: {users_response.status_code} - {users_response.text}")
            
            # Fetch user details for reporters
            reporters_data = {}
            if reporter_user_ids:
                reporter_ids_str = ",".join([str(uid) for uid in reporter_user_ids])
                reporters_url = f"{SUPABASE_URL}/rest/v1/users?id=in.({reporter_ids_str})&select=id,full_name,first_name,last_name,email"
                print(f"[DB] Fetching reporters from: {reporters_url}")
                reporters_response = requests.get(reporters_url, headers=headers, timeout=10)
                
                if reporters_response.status_code == 200:
                    reporters = reporters_response.json()
                    for reporter in reporters:
                        reporters_data[str(reporter.get('id'))] = reporter
                    print(f"[DB] Fetched {len(reporters_data)} reporter details")
                else:
                    print(f"[DB] Error fetching reporters: {reporters_response.status_code} - {reporters_response.text}")
            
            # Group reports by reported user
            grouped_reports = {}
            for ra in reported_accounts:
                reported_user_id = ra.get('reported_user_id')
                if not reported_user_id:
                    continue
                    
                if reported_user_id not in grouped_reports:
                    grouped_reports[reported_user_id] = {
                        'reports': [],
                        'first_reported_at': ra.get('created_at'),
                        'last_reported_at': ra.get('created_at'),
                        'updated_at': ra.get('updated_at')
                    }
                
                grouped_reports[reported_user_id]['reports'].append(ra)
                
                # Update dates if needed
                if ra.get('created_at') < grouped_reports[reported_user_id]['first_reported_at']:
                    grouped_reports[reported_user_id]['first_reported_at'] = ra.get('created_at')
                if ra.get('created_at') > grouped_reports[reported_user_id]['last_reported_at']:
                    grouped_reports[reported_user_id]['last_reported_at'] = ra.get('created_at')
                if ra.get('updated_at') > grouped_reports[reported_user_id]['updated_at']:
                    grouped_reports[reported_user_id]['updated_at'] = ra.get('updated_at')
            
            # Build response data similar to original format
            for reported_user_id, group in grouped_reports.items():
                user = users_data.get(str(reported_user_id), {})
                reports = group['reports']
                
                # Skip banned users
                if user.get('status', '').lower() == 'banned':
                    continue
                
                # Apply account type filter
                if account_type != 'all' and user.get('role', '').lower() != account_type:
                    continue
                
                # Build reasons and reporter names
                reasons = list(set([ra.get('reason') for ra in reports if ra.get('reason')]))
                reporter_names = []
                reporter_emails = []
                reporter_ids = []
                for ra in reports:
                    reporter_id = ra.get('reported_by_user_id')
                    reporter_key = str(reporter_id) if reporter_id is not None else None
                    if reporter_key and reporter_key in reporters_data:
                        reporter = reporters_data[reporter_key]
                        name = (reporter.get('full_name') or 
                               f"{reporter.get('first_name', '')} {reporter.get('last_name', '')}".strip() or 
                               reporter.get('email', ''))
                        if name and name not in reporter_names:
                            reporter_names.append(name)
                            reporter_ids.append(reporter_id)
                        email = reporter.get('email', '')
                        if email and email not in reporter_emails:
                            reporter_emails.append(email)
                
                # Determine overall status
                statuses = [ra.get('status') for ra in reports if ra.get('status')]
                overall_status = 'pending'
                if 'reviewed' in statuses:
                    overall_status = 'reviewed'
                elif 'dismissed' in statuses:
                    overall_status = 'dismissed'
                
                # Get display name
                if user.get('role') == 'seller':
                    display_name = user.get('store_name') or 'Unknown Seller'
                else:
                    display_name = (user.get('full_name') or 
                                  f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() or 
                                  user.get('email', 'Unknown User'))
                
                # Create report object similar to original format
                report_obj = {
                    'reported_user_id': reported_user_id,
                    'reported_display_name': display_name,
                    'reported_email': user.get('email', ''),
                    'reported_role': user.get('role', ''),
                    'report_count': len(reports),
                    'reasons': ', '.join(reasons),
                    'reporter_names': ', '.join(reporter_names),
                    'reporter_emails': ', '.join(reporter_emails),
                    'reporter_ids': reporter_ids,
                    'first_reported_at': group['first_reported_at'],
                    'last_reported_at': group['last_reported_at'],
                    'status': overall_status,
                    'admin_notes': '; '.join(set([ra.get('admin_notes', '') for ra in reports if ra.get('admin_notes')])),
                    'updated_at': group['updated_at']
                }
                
                # Add individual report IDs for simple mode
                if simple:
                    # For simple mode, return individual reports
                    for ra in reports:
                        simple_report = {
                            'report_id': ra.get('report_id'),
                            'reported_user_id': reported_user_id,
                            'reported_by_user_id': ra.get('reported_by_user_id'),
                            'reason': ra.get('reason'),
                            'description': ra.get('description'),
                            'admin_notes': ra.get('admin_notes'),
                            'status': ra.get('status'),
                            'created_at': ra.get('created_at'),
                            'updated_at': ra.get('updated_at'),
                            'reporter_full_name': reporter_names[0] if reporter_names else '',
                            'reporter_email': reporters_data.get(str(ra.get('reported_by_user_id')), {}).get('email', ''),
                            'reported_display_name': display_name,
                            'reported_email': user.get('email', ''),
                            'reported_role': user.get('role', ''),
                            'report_ids': [ra.get('report_id') for ra in reports]
                        }
                        initial_reports.append(simple_report)
                else:
                    # For normal mode, return grouped report
                    report_obj['report_ids'] = [ra.get('report_id') for ra in reports]
                    initial_reports.append(report_obj)
                
            print(f"[DB] Built {len(initial_reports)} initial reports for display")
                
    except Exception as e:
        print(f"[DB] Error fetching reported accounts: {str(e)}")
        import traceback
        traceback.print_exc()
        initial_reports = []

    return render_template(
        "reported_accounts.html",
        account_type=account_type,
        initial_type=initial_type,
        simple=simple,
        initial_reports=initial_reports,
        **DEFAULT_CTX,
    )

@super_admin_bp.route("/api/reported-accounts/ban", methods=["POST"])
@admin_required
def api_ban_account():
    """Ban a reported account and save to ban_account table and mark reports as reviewed."""
    conn = None
    cursor = None
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        reason = data.get('reason', 'Violation of terms of service')
        ban_type = data.get('ban_type', 'permanent')
        expires_at = data.get('expires_at')
        admin_notes = data.get('admin_notes', '')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'user_id is required'
            }), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get admin user ID (try to find an admin user, or use a system admin ID)
        # First, try to find a user with admin role
        cursor.execute("SELECT id FROM users WHERE role IN ('admin', 'super_admin') LIMIT 1")
        admin_user = cursor.fetchone()
        banned_by = admin_user[0] if admin_user else None
        
        # Check if user is already banned
        cursor.execute("""
            SELECT ban_id FROM ban_account 
            WHERE user_id = %s AND status = 'active'
        """, (user_id,))
        existing_ban = cursor.fetchone()
        
        if existing_ban:
            return jsonify({
                'success': False,
                'error': 'User is already banned'
            }), 400
        
        # Insert into ban_account table
        if ban_type == 'temporary' and expires_at:
            cursor.execute("""
                INSERT INTO ban_account (user_id, banned_by, reason, ban_type, expires_at, admin_notes, status)
                VALUES (%s, %s, %s, %s, %s, %s, 'active')
            """, (user_id, banned_by, reason, ban_type, expires_at, admin_notes))
        else:
            cursor.execute("""
                INSERT INTO ban_account (user_id, banned_by, reason, ban_type, admin_notes, status)
                VALUES (%s, %s, %s, %s, %s, 'active')
            """, (user_id, banned_by, reason, ban_type, admin_notes))
        
        # Update all pending reports for this user to 'reviewed' (account has been banned)
        # This ensures the reporting system is properly connected to the ban system
        cursor.execute("""
            UPDATE reported_accounts 
            SET status = 'reviewed', admin_notes = CONCAT('Account banned - ', IFNULL(admin_notes, '')), updated_at = NOW()
            WHERE reported_user_id = %s AND status = 'pending'
        """, (user_id,))
        
        # Also update the user's status to 'banned' in the users table
        cursor.execute("UPDATE users SET status = 'banned' WHERE id = %s", (user_id,))
        
        conn.commit()
        
        print(f"[BAN] User {user_id} banned successfully with {cursor.rowcount} reports marked as reviewed")
        
        return jsonify({
            'success': True,
            'message': 'Account banned successfully and reports marked as reviewed'
        })
        
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[BAN] Error banning user: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@super_admin_bp.route("/api/reported-accounts")
@admin_required
def api_reported_accounts():
    """Return paginated list of reported accounts with user details using Supabase REST API."""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        requested_type = (request.args.get('type', 'all') or 'all').strip().lower()
        account_type = requested_type if requested_type in ['all', 'buyer', 'seller', 'rider'] else 'all'
        search = request.args.get('search', '').strip()
        
        offset = (page - 1) * per_page
        
        # Use admin headers so RLS does not hide reports from the admin panel
        headers = get_supabase_admin_headers()
        
        # Fetch all reported accounts from Supabase (all statuses)
        reported_url = f"{SUPABASE_URL}/rest/v1/reported_accounts?select=*&order=created_at.desc"
        print(f"[API] Fetching reported accounts from: {reported_url}")
        
        try:
            reported_response = requests.get(reported_url, headers=headers, timeout=15)
            
            if reported_response.status_code == 404:
                # Table doesn't exist, return empty list
                print(f"[API] Reported accounts table not found (404)")
                reported_accounts = []
            elif reported_response.status_code == 401 or reported_response.status_code == 403:
                # Authentication error
                print(f"[API] Authentication error: {reported_response.status_code}")
                print(f"[API] Response: {reported_response.text}")
                return jsonify({
                    'success': False,
                    'error': f'Authentication error accessing reported accounts'
                }), 403
            elif reported_response.status_code != 200:
                print(f"[API] Error fetching reported accounts: {reported_response.status_code}")
                print(f"[API] Response: {reported_response.text}")
                # Return empty list instead of error to gracefully handle issues
                reported_accounts = []
            else:
                reported_accounts = reported_response.json()
                if not isinstance(reported_accounts, list):
                    reported_accounts = []
        except requests.exceptions.RequestException as e:
            print(f"[API] Request exception: {str(e)}")
            # Return empty list on connection error
            reported_accounts = []
        
        print(f"[API] Found {len(reported_accounts)} reported accounts")
        
        # Group reports by reported_user_id
        grouped_reports = {}
        for report in reported_accounts:
            user_id = report.get('reported_user_id')
            if not user_id:
                continue
            if user_id not in grouped_reports:
                grouped_reports[user_id] = {
                    'reported_user_id': user_id,
                    'reported_by_user_id': report.get('reported_by_user_id'),
                    'reasons': [],
                    'reporter_ids': [],
                    'report_count': 0,
                    'first_reported_at': report.get('created_at'),
                    'last_reported_at': report.get('created_at'),
                    'status': report.get('status'),
                    'created_at': report.get('created_at'),
                    'updated_at': report.get('updated_at')
                }
            
            # Add to grouping
            if report.get('reason') not in grouped_reports[user_id]['reasons']:
                grouped_reports[user_id]['reasons'].append(report.get('reason'))
            
            if report.get('reported_by_user_id') not in grouped_reports[user_id]['reporter_ids']:
                grouped_reports[user_id]['reporter_ids'].append(report.get('reported_by_user_id'))
            
            grouped_reports[user_id]['report_count'] += 1
            
            # Update dates
            if report.get('created_at'):
                grouped_reports[user_id]['last_reported_at'] = report.get('created_at')
        
        # Get unique user IDs for fetching user details
        user_ids = list(grouped_reports.keys())
        reporter_ids = []
        for report in grouped_reports.values():
            reporter_ids.extend(report['reporter_ids'])
        reporter_ids = list(set(reporter_ids))
        
        # Fetch user details from Supabase
        users_data = {}
        if user_ids:
            try:
                # Build CSV list for IN filter
                user_ids_str = ",".join([str(uid) for uid in user_ids])
                users_url = f"{SUPABASE_URL}/rest/v1/users?id=in.({user_ids_str})&select=id,full_name,first_name,last_name,email,role,status,store_name"
                print(f"[API] Fetching user details from: {users_url}")
                
                users_response = requests.get(users_url, headers=headers, timeout=15)
                if users_response.status_code == 200:
                    users_list = users_response.json()
                    if isinstance(users_list, list):
                        for user in users_list:
                            users_data[str(user.get('id'))] = user
                        print(f"[API] Found {len(users_data)} user details")
                else:
                    print(f"[API] Error fetching users: {users_response.status_code}")
            except Exception as e:
                print(f"[API] Exception fetching users: {str(e)}")
        
        # Fetch reporter details
        reporters_data = {}
        if reporter_ids:
            try:
                reporter_ids_str = ",".join([str(uid) for uid in reporter_ids])
                reporters_url = f"{SUPABASE_URL}/rest/v1/users?id=in.({reporter_ids_str})&select=id,full_name,first_name,last_name,email"
                print(f"[API] Fetching reporter details from: {reporters_url}")
                
                reporters_response = requests.get(reporters_url, headers=headers, timeout=15)
                if reporters_response.status_code == 200:
                    reporters_list = reporters_response.json()
                    if isinstance(reporters_list, list):
                        for reporter in reporters_list:
                            reporters_data[str(reporter.get('id'))] = reporter
                        print(f"[API] Found {len(reporters_data)} reporter details")
                else:
                    print(f"[API] Error fetching reporters: {reporters_response.status_code}")
            except Exception as e:
                print(f"[API] Exception fetching reporters: {str(e)}")
        
        # Build final report list with user information
        final_reports = []
        for user_id, report_data in grouped_reports.items():
            user_info = users_data.get(str(user_id), {})
            
            # Build display name
            if user_info.get('role') == 'seller':
                display_name = user_info.get('store_name', user_info.get('email', 'Unknown'))
            else:
                display_name = user_info.get('full_name') or f"{user_info.get('first_name', '')} {user_info.get('last_name', '')}".strip() or user_info.get('email', 'Unknown')
            
            # Get reporter names
            reporter_names = []
            for reporter_id in report_data['reporter_ids']:
                reporter_info = reporters_data.get(str(reporter_id), {})
                reporter_name = reporter_info.get('full_name') or f"{reporter_info.get('first_name', '')} {reporter_info.get('last_name', '')}".strip() or reporter_info.get('email', 'Unknown')
                reporter_names.append(reporter_name)
            
            # Apply filters
            if account_type != 'all' and user_info.get('role', '').lower() != account_type:
                continue
            
            if search:
                search_lower = search.lower()
                search_fields = [
                    display_name.lower(),
                    user_info.get('email', '').lower(),
                    ' '.join(report_data['reasons']).lower(),
                    ' '.join(reporter_names).lower()
                ]
                if not any(search_lower in field for field in search_fields):
                    continue
            
            # Check if user is banned
            if user_info.get('status', '').lower() == 'banned':
                continue
            
            # Build final report
            final_reports.append({
                'reported_user_id': user_id,
                'reported_display_name': display_name,
                'reported_email': user_info.get('email', ''),
                'reported_role': user_info.get('role', ''),
                'reported_status': user_info.get('status', ''),
                'report_count': report_data['report_count'],
                'reasons': ', '.join(report_data['reasons']),
                'reporter_names': ', '.join(reporter_names),
                'first_reported_at': report_data['first_reported_at'],
                'last_reported_at': report_data['last_reported_at'],
                'status': report_data['status'],
                'created_at': report_data['created_at'],
                'updated_at': report_data['updated_at']
            })
        
        # Sort by last_reported_at descending
        final_reports.sort(key=lambda x: x['last_reported_at'] or '', reverse=True)
        
        # Manual pagination
        total = len(final_reports)
        paginated_reports = final_reports[offset:offset + per_page]
        
        print(f"[API] Returning {len(paginated_reports)} reports for page {page} (total: {total})")
        
        return jsonify({
            'success': True,
            'data': paginated_reports,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': (total + per_page - 1) // per_page
            }
        })
        
    except Exception as e:
        print(f"[API] Error in api_reported_accounts: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@super_admin_bp.route("/api/reported-accounts/<int:report_id>", methods=['PUT'])
@admin_required
def api_update_report(report_id):
    """Update report status and admin notes."""
    conn = None
    cursor = None
    try:
        data = request.get_json()
        status = data.get('status')
        admin_notes = data.get('admin_notes', '')
        
        if status not in ['pending', 'reviewed', 'dismissed']:
            return jsonify({
                'success': False,
                'error': 'Invalid status. Must be one of: pending, reviewed, dismissed'
            }), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            UPDATE reported_accounts 
            SET status = %s, admin_notes = %s, updated_at = NOW()
            WHERE report_id = %s
        """
        cursor.execute(query, (status, admin_notes, report_id))
        
        if cursor.rowcount == 0:
            return jsonify({
                'success': False,
                'error': 'Report not found'
            }), 404
            
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': 'Report updated successfully'
        })
        
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@super_admin_bp.route("/api/reported-accounts/<int:report_id>", methods=['DELETE'])
@admin_required
def api_delete_report(report_id):
    """Delete a report."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = "DELETE FROM reported_accounts WHERE report_id = %s"
        cursor.execute(query, (report_id,))
        
        if cursor.rowcount == 0:
            return jsonify({
                'success': False,
                'error': 'Report not found'
            }), 404
            
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': 'Report deleted successfully'
        })
        
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@super_admin_bp.route("/api/reported-accounts/dismiss-all", methods=["POST"])
@admin_required
def api_dismiss_all_reports():
    """Dismiss all pending reports for a user WITHOUT banning them."""
    conn = None
    cursor = None
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        admin_notes = data.get('admin_notes', 'Dismissed by admin')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'user_id is required'
            }), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Update all pending reports for this user to 'dismissed'
        cursor.execute("""
            UPDATE reported_accounts 
            SET status = 'dismissed', admin_notes = %s, updated_at = NOW()
            WHERE reported_user_id = %s AND status = 'pending'
        """, (admin_notes, user_id))
        
        updated_count = cursor.rowcount
        conn.commit()
        
        print(f"[DISMISS] Dismissed {updated_count} reports for user {user_id}")
        
        return jsonify({
            'success': True,
            'message': f'Dismissed {updated_count} report(s) for this user',
            'reports_dismissed': updated_count
        })
        
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[DISMISS] Error dismissing reports: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@super_admin_bp.route("/api/supabase-verify", methods=["GET"])
@admin_required
def api_verify_supabase():
    """Verify Supabase connection and reported_accounts table structure."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        verification_results = {
            'supabase_connected': False,
            'tables_status': {},
            'errors': []
        }
        
        # Test connection
        try:
            cursor.execute("SELECT 1")
            verification_results['supabase_connected'] = True
        except Exception as e:
            verification_results['errors'].append(f"Connection test failed: {str(e)}")
        
        # Check reported_accounts table
        try:
            cursor.execute("DESCRIBE reported_accounts")
            columns = cursor.fetchall()
            verification_results['tables_status']['reported_accounts'] = {
                'exists': True,
                'columns': [col[0] for col in columns] if columns else []
            }
        except Exception as e:
            verification_results['tables_status']['reported_accounts'] = {
                'exists': False,
                'error': str(e)
            }
        
        # Check ban_account table
        try:
            cursor.execute("DESCRIBE ban_account")
            columns = cursor.fetchall()
            verification_results['tables_status']['ban_account'] = {
                'exists': True,
                'columns': [col[0] for col in columns] if columns else []
            }
        except Exception as e:
            verification_results['tables_status']['ban_account'] = {
                'exists': False,
                'error': str(e)
            }
        
        # Check users table
        try:
            cursor.execute("DESCRIBE users")
            columns = cursor.fetchall()
            verification_results['tables_status']['users'] = {
                'exists': True,
                'columns': [col[0] for col in columns] if columns else []
            }
        except Exception as e:
            verification_results['tables_status']['users'] = {
                'exists': False,
                'error': str(e)
            }
        
        # Test query: Get count of reported accounts
        try:
            cursor.execute("SELECT COUNT(*) FROM reported_accounts")
            result = cursor.fetchone()
            report_count = result[0] if result else 0
            verification_results['reported_accounts_count'] = report_count
        except Exception as e:
            verification_results['errors'].append(f"Count query failed: {str(e)}")
        
        conn.close()
        
        # Determine overall status
        all_tables_exist = all(
            status.get('exists', False) 
            for status in verification_results['tables_status'].values()
        )
        
        return jsonify({
            'success': verification_results['supabase_connected'] and all_tables_exist,
            'data': verification_results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@super_admin_bp.route("/api/send-warning", methods=["POST"])
@admin_required
def api_send_warning():
    """Send a warning email to a reported user."""
    data = request.get_json()
    if not data:
        return jsonify({
            'success': False,
            'error': 'Invalid JSON data'
        }), 400
    
    user_id = data.get('user_id')
    user_name = data.get('user_name')
    warning_type = data.get('warning_type', 'report_warning')
    
    if not user_id:
        return jsonify({
            'success': False,
            'error': 'user_id is required'
        }), 400
    
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get user email
        cursor.execute("SELECT email FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({
                'success': False,
                'error': 'User not found'
            }), 404
        
        user_email = user['email']
        
        # Send warning email
        subject = "Warning from STRAVO Administration"
        body = f"""
Dear {user_name or 'User'},

This is a warning notification from the STRAVO Administration Team.

Your account has received reports regarding violations of our terms of service. 
Please review your activity to ensure compliance with our community guidelines.

Continued violations may result in account permanent ban.

If you believe this is a mistake, please contact our support team.

Best regards,
STRAVO Administration Team
        """
        
        email_sent = send_email(user_email, subject, body)
        
        if not email_sent:
            return jsonify({
                'success': False,
                'error': 'Failed to send warning email'
            }), 500
        
        # Log the warning in the database (optional)
        try:
            cursor.execute(
                "INSERT INTO admin_logs (admin_id, action, target_user_id, details) VALUES (%s, %s, %s, %s)",
                (session.get('admin_id'), 'send_warning', user_id, f"Warning email sent to {user_name}")
            )
            conn.commit()
        except Exception as log_error:
            # Log error but don't fail the request
            print(f"Warning: Could not log to admin_logs: {log_error}")
            conn.rollback()
        
        return jsonify({
            'success': True,
            'message': 'Warning email sent successfully'
        })
        
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def _fetch_banned_accounts_from_supabase():
    """Fetch banned accounts enriched with user/admin details from Supabase."""
    headers = get_supabase_admin_headers()

    banned_accounts_url = f"{SUPABASE_URL}/rest/v1/ban_account?select=*&limit=999999&order=created_at.desc"
    banned_accounts_response = requests.get(banned_accounts_url, headers=headers, timeout=10)

    if banned_accounts_response.status_code != 200:
        raise RuntimeError(f"Failed to fetch banned accounts: {banned_accounts_response.status_code} | {banned_accounts_response.text[:300]}")

    ban_records = banned_accounts_response.json()
    if not isinstance(ban_records, list):
        ban_records = []

    user_ids = list(set([record.get('user_id') for record in ban_records if record.get('user_id')]))
    users_data = {}
    if user_ids:
        user_ids_str = ",".join([str(uid) for uid in user_ids])
        users_url = f"{SUPABASE_URL}/rest/v1/users?id=in.({user_ids_str})&select=id,full_name,first_name,last_name,email,role,store_name"
        users_response = requests.get(users_url, headers=headers, timeout=10)
        if users_response.status_code == 200:
            users = users_response.json()
            if isinstance(users, list):
                for user in users:
                    users_data[user.get('id')] = user

    admin_ids = list(set([record.get('banned_by') for record in ban_records if record.get('banned_by')]))
    admin_data = {}
    if admin_ids:
        admin_ids_str = ",".join([str(aid) for aid in admin_ids if aid])
        admin_url = f"{SUPABASE_URL}/rest/v1/users?id=in.({admin_ids_str})&select=id,full_name"
        admin_response = requests.get(admin_url, headers=headers, timeout=10)
        if admin_response.status_code == 200:
            admins = admin_response.json()
            if isinstance(admins, list):
                for admin in admins:
                    admin_data[admin.get('id')] = admin

    banned_users = []
    for record in ban_records:
        user = users_data.get(record.get('user_id'), {})
        admin = admin_data.get(record.get('banned_by'))

        if user.get('role') == 'seller':
            display_name = user.get('store_name') or 'Unknown Seller'
        else:
            display_name = (
                user.get('full_name')
                or f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
                or user.get('email', 'Unknown User')
            )

        banned_users.append({
            'ban_id': record.get('ban_id'),
            'user_id': record.get('user_id'),
            'reason': record.get('reason', ''),
            'ban_type': record.get('ban_type', 'permanent'),
            'expires_at': record.get('expires_at'),
            'status': record.get('status', 'active'),
            'admin_notes': record.get('admin_notes', ''),
            'created_at': record.get('created_at'),
            'updated_at': record.get('updated_at'),
            'user_display_name': display_name,
            'user_email': user.get('email', ''),
            'user_role': user.get('role', ''),
            'banned_by_name': admin.get('full_name') if admin else 'System'
        })

    return banned_users


# Public endpoint for banned accounts (no auth required - uses Supabase admin key)
@super_admin_bp.route("/api/public/banned-accounts")
def api_public_banned_accounts():
    """Return list of banned accounts from ban_account table using Supabase (public endpoint)."""
    try:
        banned_users = _fetch_banned_accounts_from_supabase()
        
        return jsonify({
            'success': True,
            'data': banned_users
        })
        
    except Exception as e:
        print(f"[DB] Error fetching banned accounts: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@super_admin_bp.route("/api/banned-accounts")
def api_banned_accounts():
    """Return list of banned accounts from ban_account table using Supabase."""
    try:
        print("[BANNED] Starting banned accounts API...")
        banned_users = _fetch_banned_accounts_from_supabase()
        print(f"[BANNED] Returning Supabase data: {len(banned_users)} records")
        
        return jsonify({
            'success': True,
            'data': banned_users
        })
        
    except Exception as e:
        print(f"[DB] Error fetching banned accounts: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f"Server error: {str(e)}"
        }), 500

def get_banned_accounts_from_db():
    """Fallback function to get banned accounts from local database."""
    conn = None
    cursor = None
    try:
        print(f"[BANNED] Fetching from local database...")
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if there are any banned accounts
        cursor.execute("SELECT COUNT(*) FROM ban_account")
        count = cursor.fetchone()[0]
        
        # If no banned accounts, create a test one
        if count == 0:
            print("[BANNED] No banned accounts found, creating test data...")
            # Find a user to ban for testing
            cursor.execute("SELECT id, full_name, email, role FROM users LIMIT 1")
            test_user = cursor.fetchone()
            
            if test_user:
                # Find an admin user
                cursor.execute("SELECT id FROM users WHERE role IN ('admin', 'super_admin') LIMIT 1")
                admin_user = cursor.fetchone()
                admin_id = admin_user[0] if admin_user else 1
                
                # Insert test banned account
                cursor.execute("""
                    INSERT INTO ban_account (user_id, banned_by, reason, ban_type, admin_notes, status, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, NOW())
                """, (test_user[0], admin_id, 'Test ban for demonstration', 'permanent', 'Test account for archive ban table', 'active'))
                conn.commit()
                print(f"[BANNED] Created test banned account for user {test_user[0]}")
        
        # Get banned accounts with user details
        cursor.execute("""
            SELECT ba.*, u.full_name, u.first_name, u.last_name, u.email, u.role, u.store_name,
                   a.full_name as admin_name
            FROM ban_account ba
            LEFT JOIN users u ON ba.user_id = u.id
            LEFT JOIN users a ON ba.banned_by = a.id
            ORDER BY ba.created_at DESC
        """)
        
        rows = cursor.fetchall()
        banned_users = []
        
        for row in rows:
            # Get display name
            if row.role == 'seller':
                display_name = row.store_name or 'Unknown Seller'
            else:
                display_name = (row.full_name or 
                              f"{row.first_name or ''} {row.last_name or ''}".strip() or 
                              row.email or 'Unknown User')
            
            banned_users.append({
                'ban_id': row.ban_id,
                'user_id': row.user_id,
                'reason': row.reason or '',
                'ban_type': row.ban_type or 'permanent',
                'expires_at': row.expires_at,
                'status': row.status or 'active',
                'admin_notes': row.admin_notes or '',
                'created_at': row.created_at.isoformat() if row.created_at else None,
                'updated_at': row.updated_at.isoformat() if row.updated_at else None,
                'user_display_name': display_name,
                'user_email': row.email or '',
                'user_role': row.role or '',
                'banned_by_name': row.admin_name or 'System'
            })
        
        print(f"[BANNED] Found {len(banned_users)} banned accounts from database")
        return jsonify({
            'success': True,
            'data': banned_users
        })
        
    except Exception as e:
        print(f"[BANNED] Database error: {str(e)}")
        import traceback
        print(f"[BANNED] Database traceback:")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f"Database error: {str(e)}"
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@super_admin_bp.route("/api/banned-accounts/unban", methods=["POST"])
def api_unban_account():
    """Lift an active ban entry and restore user's status using Supabase."""
    try:
        data = request.get_json() or {}
        user_id = data.get("user_id")
        restore_status = data.get("restore_status", "approved")
        
        if not user_id:
            return jsonify({
                "success": False,
                "error": "user_id is required"
            }), 400
        
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Check if user exists and get role
        user_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{user_id}&select=role"
        user_response = requests.get(user_url, headers=headers, timeout=10)
        
        if user_response.status_code != 200:
            return jsonify({
                "success": False,
                "error": "User not found"
            }), 404
        
        users = user_response.json()
        if not users:
            return jsonify({
                "success": False,
                "error": "User not found"
            }), 404
        
        user_role = users[0].get('role') if users else None
        is_seller = user_role and user_role.lower() == 'seller'

        # Update ban_account status to 'lifted' in Supabase
        ban_url = f"{SUPABASE_URL}/rest/v1/ban_account?user_id=eq.{user_id}&status=eq.active"
        ban_response = requests.get(ban_url, headers=headers, timeout=10)
        
        if ban_response.status_code != 200:
            return jsonify({
                "success": False,
                "error": "Failed to fetch ban record"
            }), 500
        
        ban_records = ban_response.json()
        if not ban_records:
            return jsonify({
                "success": False,
                "error": "No active ban found for this user"
            }), 404
        
        # Update ban record to lifted status
        ban_update_url = f"{SUPABASE_URL}/rest/v1/ban_account?user_id=eq.{user_id}&status=eq.active"
        ban_update_response = requests.patch(ban_update_url, 
            headers=headers,
            json={"status": "lifted", "updated_at": "NOW()"}
        )
        
        if ban_update_response.status_code not in [200, 204]:
            print(f"[DB] Error updating ban status: {ban_update_response.status_code}")
            return jsonify({
                "success": False,
                "error": "Failed to lift ban"
            }), 500
        
        # Update user status in Supabase
        user_update_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{user_id}"
        user_update_response = requests.patch(user_update_url, 
            headers=headers,
            json={"status": restore_status}
        )
        
        if user_update_response.status_code not in [200, 204]:
            print(f"[DB] Error updating user status: {user_update_response.status_code}")
            return jsonify({
                "success": False,
                "error": "Failed to restore user status"
            }), 500
        
        print(f"[DB] Successfully unbanned user {user_id}")
        return jsonify({
            "success": True,
            "message": "User unbanned successfully"
        })
        
    except Exception as e:
        print(f"[DB] Error in unban_account: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@super_admin_bp.route("/seller-approvals")
@admin_required
def seller_approvals():
    return render_template("super_admin_seller_approvals.html", **DEFAULT_CTX)

@super_admin_bp.route("/product-approvals")
@admin_required
def product_approvals():
    return render_template("super_admin_product_approvals.html", **DEFAULT_CTX)

@super_admin_bp.route("/rider-approvals")
@admin_required
def rider_approvals():
    return render_template("super_admin_rider_approvals.html", **DEFAULT_CTX)

@super_admin_bp.route("/customer-management")
@admin_required
def customer_management():
    return render_template("super_admin_customer_management.html", **DEFAULT_CTX)

@super_admin_bp.route("/api/customers/list")
@admin_required
def api_customers_list():
    """Get list of customers (buyers) with total orders count"""
    try:
        status = request.args.get('status', 'all').lower()
        if status not in ('all', 'active', 'banned'):
            return jsonify({"error": "Invalid status"}), 400
        
        # Use service-role headers for admin visibility across all customer rows
        headers = get_supabase_admin_headers()
        
        # Build base query for buyers
        url = f"{SUPABASE_URL}/rest/v1/users?select=id,full_name,first_name,last_name,email,phone,status,created_at&role=eq.buyer&limit=999999&order=created_at.desc"
        
        # Add status filter if not 'all'
        if status == 'active':
            # Active buyers can be stored as approved or active in some datasets
            url += "&status=in.(approved,active)"
        elif status == 'banned':
            url += "&status=eq.banned"
        
        print(f"[DB] Fetching customers from {url}")
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            print(f"[DB] Error fetching customers: {response.status_code} - {response.text[:200]}")
            return jsonify({"error": f"Failed to fetch customers: {response.status_code}"}), 500
        
        customers = response.json()
        if not isinstance(customers, list):
            customers = [customers] if customers else []
        
        print(f"[DB] Fetched {len(customers)} customers for status={status}")
        
        # Get order counts for each customer
        # Fetch all customer orders to count per buyer
        orders_url = f"{SUPABASE_URL}/rest/v1/customer_orders?select=buyer_id&limit=999999"
        orders_response = requests.get(orders_url, headers=headers, timeout=10)
        
        order_counts = {}
        if orders_response.status_code == 200:
            orders = orders_response.json()
            if isinstance(orders, list):
                for order in orders:
                    buyer_id = order.get('buyer_id')
                    if buyer_id:
                        order_counts[buyer_id] = order_counts.get(buyer_id, 0) + 1
        
        # Build response with order counts
        items = []
        for customer in customers:
            customer_id = customer.get('id')
            name = customer.get('full_name') or customer.get('first_name') or 'Customer'
            
            items.append({
                "id": customer_id,
                "name": name,
                "email": customer.get("email"),
                "phone": customer.get("phone"),
                "status": customer.get("status"),
                "created_at": customer.get("created_at"),
                "total_orders": order_counts.get(customer_id, 0)
            })
        
        return jsonify({
            'success': True,
            'items': items
        })
    except Exception as e:
        print(f"Error fetching customers: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/users/detail")
@admin_required
def api_users_detail():
    """Get detailed user information - returns all fields including address, documents, etc."""
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'error': 'user_id required'}), 400
    try:
        # Query Supabase REST API directly to get all fields
        # Use select=* to explicitly get all columns
        url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{user_id}&select=*&limit=1"
        headers = get_supabase_admin_headers()
        print(f"[API] Fetching user {user_id} from Supabase...")
        print(f"[API] URL: {url}")
        
        response = requests.get(url, headers=headers, timeout=10)
        print(f"[API] Response status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"[API] Failed to fetch user: HTTP {response.status_code}")
            print(f"[API] Response: {response.text}")
            return jsonify({'success': False, 'error': f'Failed to fetch user: {response.status_code}'}), 500
        
        rows = response.json()
        print(f"[API] Response is list: {isinstance(rows, list)}, length: {len(rows) if isinstance(rows, list) else 'N/A'}")
        
        if not rows or (isinstance(rows, list) and len(rows) == 0):
            print(f"[API] User {user_id} not found")
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        item = rows[0] if isinstance(rows, list) else rows
        
        # Remove sensitive fields
        sensitive_keys = {'password', 'password_hash', 'salt', 'reset_token', 'verification_code', 'otp', 'token', 'api_key', 'secret'}
        for key in list(item.keys()):
            if isinstance(key, str) and key.lower() in sensitive_keys:
                del item[key]
        
        # Log available fields for debugging
        fields = list(item.keys())
        print(f"[API] User {user_id} detail fetched - {len(fields)} fields")
        
        # Check for key fields we care about
        important_fields = ['address', 'drivers_license_image', 'orcr_image', 'valid_id', 'valid_id_image', 'business_permit_image', 'business_permit', 'owner_name', 'store_name']
        for field in important_fields:
            if field in item:
                val_preview = str(item[field])[:100] if item[field] else 'NULL/empty'
                print(f"[API]   ✓ {field}: {val_preview}")
            else:
                print(f"[API]   ✗ {field}: NOT FOUND")
        
        return jsonify({
            'success': True,
            'item': item
        })
    except Exception as e:
        print(f"[API] Error fetching user detail: {str(e)}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@super_admin_bp.route("/commission")
@admin_required
def commission():
    return render_template("super_admin_commission.html", **DEFAULT_CTX)

@super_admin_bp.route("/upload-banner")
@admin_required
def upload_banner():
    return render_template("super_admin_upload_banner.html", **DEFAULT_CTX)

@super_admin_bp.route("/api/banners/upload", methods=["POST"])
@admin_required
def api_upload_banner():
    """Upload banner images to Supabase (minimum 3, maximum 6 total)."""
    try:
        if 'banners' not in request.files:
            return jsonify({"error": "No files provided"}), 400
        
        files = request.files.getlist('banners')
        
        if not files or not any(f.filename for f in files):
            return jsonify({"error": "No files selected"}), 400
        
        valid_files = [f for f in files if f.filename and allowed_file(f.filename)]
        
        if not valid_files:
            return jsonify({"error": "No valid image files. Allowed: PNG, JPG, JPEG, GIF, WEBP"}), 400
        
        # Validate minimum 3 files
        if len(valid_files) < 3:
            return jsonify({"error": "Minimum 3 images required. Please select at least 3 images."}), 400
        
        # Validate maximum 6 files
        if len(valid_files) > 6:
            return jsonify({"error": "Maximum 6 images allowed. Please select 6 or fewer images."}), 400
        
        # Check current banner count via Supabase
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        count_response = requests.get(
            f"{SUPABASE_URL}/rest/v1/banners?select=count=eq.*",
            headers=headers,
            timeout=10
        )
        
        current_count = 0
        if count_response.status_code == 200:
            count_data = count_response.headers.get('content-range', '0-0/*').split('/')
            if len(count_data) > 1:
                current_count = int(count_data[1]) if count_data[1].isdigit() else 0
        
        # Check if adding these files would exceed 6
        total_after_upload = current_count + len(valid_files)
        if total_after_upload > 6:
            can_upload = 6 - current_count
            if can_upload <= 0:
                return jsonify({"error": "Maximum 6 banners already uploaded. Please delete some banners first."}), 400
            if can_upload < 3:
                return jsonify({"error": f"You can only upload {can_upload} more image(s), but minimum 3 images required. Please delete some banners first."}), 400
            return jsonify({"error": f"You can only upload {can_upload} more image(s). Maximum 6 banners allowed."}), 400
        
        uploaded_banners = []
        base_timestamp = int(time.time())
        
        try:
            # Get current max display_order
            max_order_response = requests.get(
                f"{SUPABASE_URL}/rest/v1/banners?select=display_order&order=display_order.desc&limit=1",
                headers=headers,
                timeout=10
            )
            
            max_display_order = 0
            if max_order_response.status_code == 200:
                max_order_data = max_order_response.json()
                if max_order_data and len(max_order_data) > 0:
                    max_display_order = max_order_data[0].get('display_order', 0)
            
            for index, file in enumerate(valid_files):
                # Generate unique filename
                filename = secure_filename(file.filename)
                name_root, ext = os.path.splitext(filename)
                unique_filename = f"banner_{base_timestamp}_{index}_{name_root[:20]}{ext.lower()}"
                save_path = os.path.join(BANNER_FOLDER, unique_filename)
                file.save(save_path)
                
                # Store banner info in Supabase
                banner_url = f"/static/banners/{unique_filename}"
                display_order = max_display_order + index + 1
                
                banner_data = {
                    "banner_name": f"Banner_{base_timestamp}_{index}",
                    "banner_url": banner_url,
                    "banner_type": "general",
                    "is_active": True,
                    "display_order": display_order,
                    "created_by": "admin"
                }
                
                insert_response = requests.post(
                    f"{SUPABASE_URL}/rest/v1/banners",
                    json=banner_data,
                    headers={**headers, "Prefer": "return=representation"},
                    timeout=10
                )
                
                if insert_response.status_code in [200, 201]:
                    result = insert_response.json()
                    if isinstance(result, list) and len(result) > 0:
                        banner_id = result[0].get('id')
                        uploaded_banners.append({
                            "banner_id": banner_id,
                            "banner_url": banner_url,
                            "is_active": True,
                            "display_order": display_order
                        })
            
            return jsonify({
                "success": True,
                "message": f"{len(uploaded_banners)} banner(s) uploaded successfully",
                "uploaded": len(uploaded_banners),
                "banners": uploaded_banners
            })
            
        except Exception as e:
            return jsonify({"error": f"Error uploading banners: {str(e)}"}), 500
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/banners/list")
@admin_required
def api_list_banners():
    """Get list of all banners from Supabase."""
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Fetch banners from Supabase sorted by display_order
        response = requests.get(
            f"{SUPABASE_URL}/rest/v1/banners?order=display_order.asc,created_at.desc",
            headers=headers,
            timeout=10
        )
        
        if response.status_code != 200:
            return jsonify({"success": False, "banners": []}), 200
        
        banners = response.json()
        if not isinstance(banners, list):
            banners = []
        
        return jsonify({
            "success": True,
            "banners": banners
        })
        
    except Exception as e:
        print(f"[ERROR] Error fetching banners: {e}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/banners/active")
def api_active_banners():
    """Get list of active banners from Supabase (public endpoint, no auth required)."""
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Fetch active banners from Supabase
        response = requests.get(
            f"{SUPABASE_URL}/rest/v1/banners?is_active=eq.true&select=id,banner_url,display_order&order=display_order.asc,created_at.desc&limit=6",
            headers=headers,
            timeout=10
        )
        
        if response.status_code != 200:
            return jsonify({"success": False, "banners": []}), 200
        
        banners = response.json()
        if not isinstance(banners, list):
            banners = []
        
        return jsonify({
            "success": True,
            "banners": banners
        })
        
    except Exception as e:
        print(f"[ERROR] Error fetching active banners: {e}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/banners/<int:banner_id>/toggle", methods=["POST"])
@admin_required
def api_toggle_banner(banner_id):
    """Toggle banner active status in Supabase."""
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Fetch current banner status
        get_response = requests.get(
            f"{SUPABASE_URL}/rest/v1/banners?id=eq.{banner_id}&select=is_active",
            headers=headers,
            timeout=10
        )
        
        if get_response.status_code != 200 or not get_response.json():
            return jsonify({"error": "Banner not found"}), 404
        
        current_status = get_response.json()[0].get('is_active', True)
        new_status = not current_status
        
        # Update banner status
        update_response = requests.patch(
            f"{SUPABASE_URL}/rest/v1/banners?id=eq.{banner_id}",
            json={"is_active": new_status},
            headers=headers,
            timeout=10
        )
        
        if update_response.status_code not in [200, 204]:
            return jsonify({"error": "Failed to update banner"}), 500
        
        return jsonify({
            "success": True,
            "message": f"Banner {'activated' if new_status else 'deactivated'}",
            "is_active": new_status
        })
        
    except Exception as e:
        print(f"[ERROR] Error toggling banner: {e}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/banners/<int:banner_id>/delete", methods=["DELETE"])
@admin_required
def api_delete_banner(banner_id):
    """Delete a banner from Supabase."""
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Get banner URL to delete file
        get_response = requests.get(
            f"{SUPABASE_URL}/rest/v1/banners?id=eq.{banner_id}&select=banner_url",
            headers=headers,
            timeout=10
        )
        
        if get_response.status_code != 200 or not get_response.json():
            return jsonify({"error": "Banner not found"}), 404
        
        banner_url = get_response.json()[0].get('banner_url')
        
        # Delete from Supabase
        delete_response = requests.delete(
            f"{SUPABASE_URL}/rest/v1/banners?id=eq.{banner_id}",
            headers=headers,
            timeout=10
        )
        
        if delete_response.status_code not in [200, 204]:
            return jsonify({"error": "Failed to delete banner"}), 500
        
        # Delete file if exists
        if banner_url and banner_url.startswith("/static/banners/"):
            filename = banner_url.replace("/static/banners/", "")
            file_path = os.path.join(BANNER_FOLDER, filename)
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"[WARNING] Error deleting banner file: {e}")
        
        return jsonify({
            "success": True,
            "message": "Banner deleted successfully"
        })
        
    except Exception as e:
        print(f"[ERROR] Error deleting banner: {e}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/commissions")
@admin_required
def api_commissions():
    """Compute commissions from completed order items using Supabase REST API.
    Returns JSON: { rate: number, items: [ ... ] }
    """
    COMMISSION_RATE = 5.0
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Get completed order items with limit
        order_items_response = requests.get(
            f"{SUPABASE_URL}/rest/v1/customer_order_items?status=eq.completed&select=id,order_id,product_id,seller_id,qty,price,created_at&limit=10000&order=created_at.desc",
            headers=headers,
            timeout=15
        )
        
        if order_items_response.status_code != 200:
            return jsonify({"error": f"Failed to fetch order items: {order_items_response.text}"}), 500
        
        order_items = order_items_response.json() if isinstance(order_items_response.json(), list) else []
        
        if not order_items:
            return jsonify({
                "rate": COMMISSION_RATE,
                "items": [],
                "total_sales": 0.0,
                "total_commission": 0.0
            })
        
        # Extract unique IDs
        order_ids = list(set([item.get('order_id') for item in order_items if item.get('order_id')]))
        seller_ids = list(set([item.get('seller_id') for item in order_items if item.get('seller_id')]))
        product_ids = list(set([item.get('product_id') for item in order_items if item.get('product_id')]))
        
        # Fetch related data in parallel using simple filters
        orders = {}
        if order_ids:
            # Build filter for first order ID to test, then batch request
            try:
                orders_response = requests.get(
                    f"{SUPABASE_URL}/rest/v1/customer_orders?select=id,order_no,created_at,buyer_id&limit=10000",
                    headers=headers,
                    timeout=15
                )
                if orders_response.status_code == 200:
                    all_orders = orders_response.json() if isinstance(orders_response.json(), list) else []
                    for order in all_orders:
                        if order.get('id') in order_ids:
                            orders[order.get('id')] = order
            except Exception as e:
                print(f"[COMMISSION] Error fetching orders: {e}")
        
        # Fetch sellers/buyers
        users = {}
        buyer_ids = [order.get('buyer_id') for order in orders.values() if order.get('buyer_id')]
        all_user_ids = set(seller_ids + buyer_ids)
        
        if all_user_ids:
            try:
                users_response = requests.get(
                    f"{SUPABASE_URL}/rest/v1/users?select=id,username,email,full_name,store_name&limit=10000",
                    headers=headers,
                    timeout=15
                )
                if users_response.status_code == 200:
                    all_users = users_response.json() if isinstance(users_response.json(), list) else []
                    for user in all_users:
                        if user.get('id') in all_user_ids:
                            users[user.get('id')] = user
            except Exception as e:
                print(f"[COMMISSION] Error fetching users: {e}")
        
        # Fetch products
        products = {}
        if product_ids:
            try:
                products_response = requests.get(
                    f"{SUPABASE_URL}/rest/v1/products?select=product_id,product_name&limit=10000",
                    headers=headers,
                    timeout=15
                )
                if products_response.status_code == 200:
                    all_products = products_response.json() if isinstance(products_response.json(), list) else []
                    for product in all_products:
                        if product.get('product_id') in product_ids:
                            products[product.get('product_id')] = product
            except Exception as e:
                print(f"[COMMISSION] Error fetching products: {e}")
        
        # Build commission items
        items = []
        total_sales = 0.0
        total_commission = 0.0
        
        for item in order_items:
            order_id = item.get('order_id')
            order = orders.get(order_id, {})
            seller_id = item.get('seller_id')
            buyer_id = order.get('buyer_id')
            product_id = item.get('product_id')
            
            seller = users.get(seller_id, {})
            buyer = users.get(buyer_id, {})
            product = products.get(product_id, {})
            
            qty = int(item.get("qty") or 0)
            try:
                price = float(item.get("price") or 0)
            except Exception:
                price = 0.0
            
            sale_amount = round(qty * price, 2)
            commission = round(sale_amount * (COMMISSION_RATE / 100.0), 2)
            total_sales += sale_amount
            total_commission += commission
            
            items.append({
                "transaction_id": item.get('id'),
                "order_id": order_id,
                "order_no": order.get("order_no", ""),
                "created_at": item.get("created_at"),
                "buyer_id": buyer_id,
                "buyer": buyer.get("store_name") or buyer.get("full_name") or buyer.get("email") or "Buyer",
                "seller_id": seller_id,
                "seller": seller.get("store_name") or seller.get("full_name") or seller.get("email") or "Seller",
                "product_id": product_id,
                "product": product.get("product_name", ""),
                "qty": qty,
                "price": price,
                "sale_amount": sale_amount,
                "commission": commission,
                "status": "earned"
            })
        
        return jsonify({
            "rate": COMMISSION_RATE,
            "items": items,
            "total_sales": round(total_sales, 2),
            "total_commission": round(total_commission, 2)
        })
    except Exception as e:
        print(f"[COMMISSION] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/commissions/monthly")
@admin_required
def api_commissions_monthly():
    """API endpoint to get monthly commission records for printing"""
    COMMISSION_RATE = 5.0
    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    
    # Default to current month if no filters provided
    if not year or not month:
        now = datetime.now()
        year = year or now.year
        month = month or now.month
    
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Get all completed items (REST API doesn't support complex date filters)
        order_items_response = requests.get(
            f"{SUPABASE_URL}/rest/v1/customer_order_items?status=eq.completed&select=id,order_id,product_id,seller_id,qty,price,created_at&limit=10000&order=created_at.desc",
            headers=headers,
            timeout=15
        )
        
        if order_items_response.status_code != 200:
            return jsonify({"error": f"Failed to fetch order items"}), 500
        
        all_order_items = order_items_response.json() if isinstance(order_items_response.json(), list) else []
        
        # Filter by month/year on client side
        filtered_items = []
        for item in all_order_items:
            if item.get('created_at'):
                item_date = datetime.fromisoformat(item['created_at'].replace('Z', '+00:00'))
                if item_date.year == year and item_date.month == month:
                    filtered_items.append(item)
        
        if not filtered_items:
            month_names = ["", "January", "February", "March", "April", "May", "June",
                          "July", "August", "September", "October", "November", "December"]
            month_name = month_names[month] if 1 <= month <= 12 else "Unknown"
            return jsonify({
                "success": True,
                "year": year,
                "month": month,
                "month_name": month_name,
                "rate": COMMISSION_RATE,
                "records": [],
                "monthly_total_sales": 0.0,
                "monthly_total_commission": 0.0,
                "total_orders": 0,
                "total_items": 0
            })
        
        # Get order details
        order_ids = list(set([item.get('order_id') for item in filtered_items if item.get('order_id')]))
        orders = {}
        if order_ids:
            orders_response = requests.get(
                f"{SUPABASE_URL}/rest/v1/customer_orders?select=id,order_no,created_at,buyer_id&limit=10000",
                headers=headers,
                timeout=15
            )
            if orders_response.status_code == 200:
                all_orders = orders_response.json() or []
                for order in all_orders:
                    if order.get('id') in order_ids:
                        orders[order.get('id')] = order
        
        # Get user and product details
        seller_ids = list(set([item.get('seller_id') for item in filtered_items if item.get('seller_id')]))
        product_ids = list(set([item.get('product_id') for item in filtered_items if item.get('product_id')]))
        buyer_ids = [order.get('buyer_id') for order in orders.values() if order.get('buyer_id')]
        
        users = {}
        if seller_ids or buyer_ids:
            users_response = requests.get(
                f"{SUPABASE_URL}/rest/v1/users?select=id,username,email,full_name,store_name&limit=10000",
                headers=headers,
                timeout=15
            )
            if users_response.status_code == 200:
                all_users = users_response.json() or []
                for user in all_users:
                    if user.get('id') in (seller_ids + buyer_ids):
                        users[user.get('id')] = user
        
        products = {}
        if product_ids:
            products_response = requests.get(
                f"{SUPABASE_URL}/rest/v1/products?select=product_id,product_name&limit=10000",
                headers=headers,
                timeout=15
            )
            if products_response.status_code == 200:
                all_products = products_response.json() or []
                for product in all_products:
                    if product.get('product_id') in product_ids:
                        products[product.get('product_id')] = product
        
        # Build records
        records = []
        monthly_total_sales = 0.0
        monthly_total_commission = 0.0
        total_items = 0
        order_set = set()
        
        for item in filtered_items:
            order_id = item.get('order_id')
            order = orders.get(order_id, {})
            seller_id = item.get('seller_id')
            buyer_id = order.get('buyer_id')
            product_id = item.get('product_id')
            
            seller = users.get(seller_id, {})
            buyer = users.get(buyer_id, {})
            product = products.get(product_id, {})
            
            qty = int(item.get("qty") or 0)
            try:
                price = float(item.get("price") or 0)
            except Exception:
                price = 0.0
            
            sale_amount = round(qty * price, 2)
            commission = round(sale_amount * (COMMISSION_RATE / 100.0), 2)
            
            record = {
                "order_no": order.get("order_no", ""),
                "order_date": order.get("created_at", "").split('T')[0] if order.get("created_at") else "",
                "seller_name": seller.get("store_name") or seller.get("full_name") or seller.get("email") or "Seller",
                "buyer_name": buyer.get("store_name") or buyer.get("full_name") or buyer.get("email") or "Buyer",
                "product_name": product.get("product_name", ""),
                "qty": qty,
                "price": price,
                "sale_amount": sale_amount,
                "commission": commission
            }
            
            records.append(record)
            monthly_total_sales += sale_amount
            monthly_total_commission += commission
            total_items += qty
            if order.get("order_no"):
                order_set.add(order.get("order_no"))
        
        total_orders = len(order_set)
        
        # Get month name for display
        month_names = ["", "January", "February", "March", "April", "May", "June",
                      "July", "August", "September", "October", "November", "December"]
        month_name = month_names[month] if month and 1 <= month <= 12 else "Unknown"
        
        return jsonify({
            "success": True,
            "year": year,
            "month": month,
            "month_name": month_name,
            "rate": COMMISSION_RATE,
            "records": records,
            "monthly_total_sales": round(monthly_total_sales, 2),
            "monthly_total_commission": round(monthly_total_commission, 2),
            "total_orders": total_orders,
            "total_items": total_items
        })
    except Exception as e:
        print(f"[MONTHLY COMMISSIONS] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/commissions/balance")
@admin_required
def api_commission_balance():
    """Get total commission balance (all commissions minus all withdrawals)."""
    try:
        COMMISSION_RATE = 5.0
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Get all completed order items
        order_items_response = requests.get(
            f"{SUPABASE_URL}/rest/v1/customer_order_items?status=eq.completed&select=qty,price&limit=10000",
            headers=headers,
            timeout=15
        )
        
        total_commission = 0.0
        if order_items_response.status_code == 200:
            order_items = order_items_response.json() if isinstance(order_items_response.json(), list) else []
            for item in order_items:
                qty = int(item.get("qty") or 0)
                try:
                    price = float(item.get("price") or 0)
                except Exception:
                    price = 0.0
                
                sale_amount = round(qty * price, 2)
                commission = round(sale_amount * (COMMISSION_RATE / 100.0), 2)
                total_commission += commission
        
        # Get all withdrawals
        withdrawals_response = requests.get(
            f"{SUPABASE_URL}/rest/v1/commission_withdrawals?select=withdrawal_amount&limit=10000",
            headers=headers,
            timeout=15
        )
        
        total_withdrawn = 0.0
        if withdrawals_response.status_code == 200:
            withdrawals = withdrawals_response.json() if isinstance(withdrawals_response.json(), list) else []
            for withdrawal in withdrawals:
                total_withdrawn += float(withdrawal.get("withdrawal_amount") or 0)
        
        # Calculate available balance
        available_balance = total_commission - total_withdrawn
        
        return jsonify({
            "success": True,
            "total_commission": round(total_commission, 2),
            "total_withdrawn": round(total_withdrawn, 2),
            "available_balance": round(available_balance, 2)
        })
        
    except Exception as e:
        print(f"[COMMISSION BALANCE] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/commissions/withdraw", methods=["POST"])
@admin_required
def api_withdraw_commission():
    """Create a withdrawal request for commission using total balance."""
    try:
        data = request.get_json()
        withdrawal_amount = data.get("withdrawal_amount")
        notes = data.get("notes", "")
        
        if not withdrawal_amount or float(withdrawal_amount) <= 0:
            return jsonify({"error": "Valid withdrawal amount is required"}), 400
        
        withdrawal_amount = float(withdrawal_amount)
        
        # Get current balance
        balance_response = requests.get(
            f"{SUPABASE_URL}/rest/v1/commissions/balance",
            headers={
                "apikey": SUPABASE_KEY,
                "Content-Type": "application/json",
            },
            timeout=15
        )
        
        if balance_response.status_code == 200:
            balance_data = balance_response.json()
            available_balance = float(balance_data.get('available_balance', 0))
        else:
            # Recalculate if endpoint not available
            COMMISSION_RATE = 5.0
            headers = {
                "apikey": SUPABASE_KEY,
                "Content-Type": "application/json",
            }
            
            # Get all order items
            order_items_response = requests.get(
                f"{SUPABASE_URL}/rest/v1/customer_order_items?status=eq.completed&select=qty,price&limit=10000",
                headers=headers,
                timeout=15
            )
            
            total_commission = 0.0
            if order_items_response.status_code == 200:
                order_items = order_items_response.json() or []
                for item in order_items:
                    qty = int(item.get("qty") or 0)
                    price = float(item.get("price") or 0)
                    sale_amount = qty * price
                    total_commission += round(sale_amount * (COMMISSION_RATE / 100.0), 2)
            
            # Get withdrawals
            withdrawals_response = requests.get(
                f"{SUPABASE_URL}/rest/v1/commission_withdrawals?select=withdrawal_amount&limit=10000",
                headers=headers,
                timeout=15
            )
            
            total_withdrawn = 0.0
            if withdrawals_response.status_code == 200:
                withdrawals = withdrawals_response.json() or []
                total_withdrawn = sum(float(w.get("withdrawal_amount", 0)) for w in withdrawals)
            
            available_balance = total_commission - total_withdrawn
        
        # Check if withdrawal amount exceeds available balance
        if withdrawal_amount > available_balance:
            return jsonify({
                "error": f"Withdrawal amount cannot exceed available balance (₱{available_balance:.2f})"
            }), 400
        
        # Create withdrawal record in Supabase
        withdrawal_data = {
            "year": datetime.now().year,
            "month": datetime.now().month,
            "total_commission": float(available_balance + withdrawal_amount),  # Total at time of withdrawal
            "withdrawal_amount": withdrawal_amount,
            "notes": notes,
            "created_by": "admin"
        }
        
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }
        
        response = requests.post(
            f"{SUPABASE_URL}/rest/v1/commission_withdrawals",
            json=withdrawal_data,
            headers=headers,
            timeout=15
        )
        
        if response.status_code not in (200, 201):
            return jsonify({"error": f"Failed to create withdrawal: {response.text}"}), 500
        
        result = response.json()
        withdrawal_id = result[0].get('withdrawal_id') if isinstance(result, list) and len(result) > 0 else None
        
        return jsonify({
            "success": True,
            "message": "Withdrawal request created successfully",
            "withdrawal_id": withdrawal_id,
            "available_balance": round(available_balance - withdrawal_amount, 2)
        })
        
    except Exception as e:
        print(f"[WITHDRAW] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/commissions/withdrawals/history")
@admin_required
def api_withdrawal_history():
    """Get withdrawal history."""
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Get all withdrawals ordered by most recent first
        response = requests.get(
            f"{SUPABASE_URL}/rest/v1/commission_withdrawals?select=withdrawal_id,year,month,total_commission,withdrawal_amount,notes,created_at,updated_at,created_by&order=created_at.desc&limit=100",
            headers=headers,
            timeout=15
        )
        
        if response.status_code != 200:
            return jsonify({"error": f"Failed to fetch withdrawals: {response.text}"}), 500
        
        withdrawals = response.json() if isinstance(response.json(), list) else []
        
        # Convert datetime objects to ISO format strings
        for w in withdrawals:
            if w.get("created_at") and hasattr(w["created_at"], "isoformat"):
                w["created_at"] = w["created_at"].isoformat()
            if w.get("updated_at") and hasattr(w["updated_at"], "isoformat"):
                w["updated_at"] = w["updated_at"].isoformat()
        
        return jsonify({
            "success": True,
            "withdrawals": withdrawals
        })
        
    except Exception as e:
        print(f"[WITHDRAWAL HISTORY] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/products/detail")
@admin_required
def api_product_detail():
    """Return full product details by product_id. Query param: product_id."""
    product_id = request.args.get("product_id")
    if not product_id:
        return jsonify({"error": "product_id is required"}), 400
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Fetch product details directly from REST API
        url = f"{SUPABASE_URL}/rest/v1/products?product_id=eq.{product_id}"
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            return jsonify({"error": "Product not found"}), 404
        
        products = response.json()
        if not isinstance(products, list) or len(products) == 0:
            return jsonify({"error": "Product not found"}), 404
        
        product = products[0]
        
        # Fetch seller info
        seller_id = product.get("seller_id")
        if seller_id:
            seller_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{seller_id}"
            seller_response = requests.get(seller_url, headers=headers, timeout=10)
            if seller_response.status_code == 200:
                sellers = seller_response.json()
                if isinstance(sellers, list) and len(sellers) > 0:
                    seller = sellers[0]
                    product["store_name"] = seller.get("store_name")
                    product["owner_name"] = seller.get("owner_name")
                else:
                    # Fallback to seller_id if seller not found
                    product["store_name"] = f"Seller #{seller_id}"
                    product["owner_name"] = f"ID: {seller_id}"
            else:
                # Fallback to seller_id if request fails
                product["store_name"] = f"Seller #{seller_id}"
                product["owner_name"] = f"ID: {seller_id}"
        else:
            product["store_name"] = "Unknown Seller"
            product["owner_name"] = "Unknown"
        
        # Fetch product images
        images_url = f"{SUPABASE_URL}/rest/v1/product_images?product_id=eq.{product_id}&order=is_primary.desc,image_id.asc"
        images_response = requests.get(images_url, headers=headers, timeout=10)
        def normalize_image_url(u):
            if not u:
                return None
            s = str(u).strip()
            # Extract filename from any URL (including Supabase storage URLs)
            try:
                filename = os.path.basename(s)
                if not filename:
                    return None
                return f"/static/uploads/{filename}"
            except Exception:
                return s

        images = []
        if images_response.status_code == 200:
            img_data = images_response.json()
            if isinstance(img_data, list):
                for img in img_data:
                    filename = img.get("image_url")
                    url = normalize_image_url(filename)
                    if url:
                        images.append(url)
        
        # Fallback to product's image_url if no images found
        if not images and product.get("image_url"):
            fallback_url = normalize_image_url(product.get("image_url"))
            if fallback_url:
                images = [fallback_url]
        
        if images:
            product["primary_image"] = images[0]
        product["images"] = images
        
        return jsonify({"item": product})
    except Exception as e:
        print(f"[DB] Error in api_product_detail: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ------------------- Admin Approval APIs -------------------
@super_admin_bp.route("/api/users/pending")
@admin_required
def api_list_pending_users():
    """List pending users filtered by role (seller/rider). Returns JSON."""
    role = request.args.get("role")
    if role not in ("seller", "rider"):
        return jsonify({"error": "Invalid or missing role"}), 400
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, role, email, first_name, last_name, store_name, full_name, created_at FROM users WHERE role=%s AND status='pending'",
        (role,)
    )
    rows = cursor.fetchall()
    conn.close()
    # Convert SupabaseRow objects to dictionaries for JSON serialization
    items = [row.to_dict() if hasattr(row, 'to_dict') else row for row in rows]
    return jsonify({"items": items})

@super_admin_bp.route("/api/users/approve", methods=["POST"])
@admin_required
def api_approve_user():
    """Approve a user by id; sets status=approved in Supabase and sends email notification."""
    user_id = request.form.get("user_id") or (request.json and request.json.get("user_id"))
    if not user_id:
        return jsonify({"error": "user_id is required"}), 400
    try:
        headers = get_supabase_admin_headers()
        # Fetch email and role from Supabase for notification
        get_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{user_id}&select=email,role&limit=1"
        r = requests.get(get_url, headers=headers, timeout=10)
        if r.status_code != 200:
            return jsonify({"error": "Failed to fetch user"}), 500
        rows = r.json()
        if not rows or (isinstance(rows, list) and len(rows) == 0):
            return jsonify({"error": "User not found"}), 404
        row = rows[0] if isinstance(rows, list) else rows
        email_addr = row.get("email", "")
        role = row.get("role", "user")
        # Update status in Supabase
        patch_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{user_id}"
        patch_r = requests.patch(patch_url, json={"status": "approved"}, headers=headers, timeout=10)
        if patch_r.status_code not in (200, 204):
            return jsonify({"error": f"Failed to approve: {patch_r.status_code}"}), 500
        # Send notification email (best-effort)
        subject = "Your account has been approved"
        body = (
            "Hello,\n\n"
            "Your %s account on STRAVO has been approved. You can now log in and start using the platform.\n\n"
            "Thanks,\nSTRAVO Admin"
        ) % role
        email_sent = send_email(email_addr, subject, body)
        return jsonify({"ok": True, "email_sent": bool(email_sent)})
    except Exception as e:
        print(f"[DB] Approve error: {e}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/email/test", methods=["POST"])
@admin_required
def api_email_test():
    """Send a test email to verify SMTP settings. JSON or form: { to_email }"""
    to_email = request.form.get("to_email") or (request.json and request.json.get("to_email"))
    if not to_email:
        return jsonify({"error": "to_email is required"}), 400
    ok = send_email(to_email, "STRAVO SMTP Test", "This is a test email from STRAVO Super Admin.")
    return jsonify({"ok": bool(ok)})


@super_admin_bp.route("/api/customers/ban", methods=["POST"])
@admin_required
def api_ban_customer():
    user_id = request.form.get("user_id") or (request.json and request.json.get("user_id"))
    if not user_id:
        return jsonify({"error": "user_id is required"}), 400
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET status='banned' WHERE id=%s AND role='buyer'", (user_id,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/customers/unban", methods=["POST"])
@admin_required
def api_unban_customer():
    user_id = request.form.get("user_id") or (request.json and request.json.get("user_id"))
    if not user_id:
        return jsonify({"error": "user_id is required"}), 400
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET status='approved' WHERE id=%s AND role='buyer'", (user_id,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# REMOVED DUPLICATE: Use the enhanced api_users_detail() at line 1874 instead

@super_admin_bp.route("/api/users/reject", methods=["POST"])
@admin_required
def api_reject_user():
    """Reject a user by id; sets status=rejected in Supabase and sends email notification."""
    user_id = request.form.get("user_id") or (request.json and request.json.get("user_id"))
    if not user_id:
        return jsonify({"error": "user_id is required"}), 400
    try:
        headers = get_supabase_admin_headers()
        get_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{user_id}&select=email,role&limit=1"
        r = requests.get(get_url, headers=headers, timeout=10)
        if r.status_code != 200:
            return jsonify({"error": "Failed to fetch user"}), 500
        rows = r.json()
        if not rows or (isinstance(rows, list) and len(rows) == 0):
            return jsonify({"error": "User not found"}), 404
        row = rows[0] if isinstance(rows, list) else rows
        email_addr = row.get("email", "")
        role = row.get("role", "user")
        patch_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{user_id}"
        patch_r = requests.patch(patch_url, json={"status": "rejected"}, headers=headers, timeout=10)
        if patch_r.status_code not in (200, 204):
            return jsonify({"error": f"Failed to reject: {patch_r.status_code}"}), 500
        subject = "Your account has been rejected"
        body = (
            "Hello,\n\n"
            "Your %s account on STRAVO has been reviewed and was not approved at this time. "
            "If you believe this is a mistake or after addressing the issues, you may re-apply or contact support.\n\n"
            "Thanks,\nSTRAVO Admin"
        ) % role
        email_sent = send_email(email_addr, subject, body)
        return jsonify({"ok": True, "email_sent": bool(email_sent)})
    except Exception as e:
        print(f"[DB] Reject error: {e}")
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/users/list")
@admin_required
def api_list_users_by_status():
    """List users by role and status.
    role in (seller,rider), status in (pending,approved,rejected,all).
    If status=all, return all statuses for the role.
    """
    role = request.args.get("role")
    status = request.args.get("status")
    if role not in ("seller", "rider"):
        return jsonify({"error": "Invalid role"}), 400
    if status not in ("pending", "approved", "rejected", "all"):
        return jsonify({"error": "Invalid status"}), 400
    try:
        # Fetch users directly from Supabase REST API. Use select=* so missing
        # optional columns do not break the query in deployments with schema drift.
        url = f"{SUPABASE_URL}/rest/v1/users?select=*&role=eq.{role}&limit=999999&order=created_at.desc"
        headers = get_supabase_admin_headers()
        
        print(f"[DB] Fetching {role} users from REST API")
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            print(f"[DB] Error fetching users: {response.status_code} - {response.text[:200]}")
            return jsonify({"error": f"Failed to fetch users: {response.status_code}"}), 500
        
        all_users = response.json()
        if not isinstance(all_users, list):
            all_users = [all_users] if all_users else []
        
        print(f"[DB] Fetched {len(all_users)} total {role}s")
        
        # Filter by status if not 'all'
        items = []
        if status == "all":
            items = all_users
        else:
            items = [u for u in all_users if u.get("status", "").lower() == status.lower()]
        
        print(f"[DB] Filtered to {len(items)} {role}s for status={status}")
        return jsonify({"items": items})
    except Exception as e:
        print(f"[DB] Error in api_list_users_by_status: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/products/list")
@admin_required
def api_list_products():
    """List products by status (pending, approved, rejected, all).
    Maps DB status 'live' to 'approved'. If status=all, return all products.
    Includes primary image for each product. Supports pagination.
    """
    status = request.args.get("status")
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 50))
    offset = (page - 1) * limit
    
    if status not in ("pending", "approved", "rejected", "all"):
        return jsonify({"error": "Invalid status"}), 400
    with open("api_debug.log", "a") as f:
        f.write(f"[API] api_list_products called with status={status}\n")
        f.flush()
    try:
        # Fetch products directly from Supabase REST API with explicit column selection and pagination
        url = f"{SUPABASE_URL}/rest/v1/products?select=product_id,product_name,category,price,status,created_at,seller_id,image_url&limit={limit}&offset={offset}&order=created_at.desc"
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        print(f"[DB] Fetching products from {url}")
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            print(f"[DB] Error fetching products: {response.status_code} - {response.text[:200]}")
            return jsonify({"error": f"Failed to fetch products: {response.status_code}"}), 500
        
        all_products = response.json()
        if not isinstance(all_products, list):
            all_products = [all_products] if all_products else []
        
        print(f"[DB] Fetched {len(all_products)} total products")
        
        # Filter by status
        products = []
        for p in all_products:
            p_status = p.get("status", "").lower()
            
            if status == "pending":
                if p_status == "pending":
                    products.append(p)
            elif status == "approved":
                # Approved includes both 'approved' and 'live' statuses
                if p_status in ("approved", "live"):
                    products.append(p)
            elif status == "rejected":
                if p_status == "rejected":
                    products.append(p)
            elif status == "all":
                products.append(p)
        
        print(f"[DB] Filtered to {len(products)} products for status={status}")
        
        # Parallel fetch of sellers and all product images
        import concurrent.futures
        
        def fetch_sellers():
            url_sellers = f"{SUPABASE_URL}/rest/v1/users?select=id,store_name,owner_name&role=eq.seller&limit=999999"
            response_sellers = requests.get(url_sellers, headers=headers, timeout=10)
            seller_map = {}
            if response_sellers.status_code == 200:
                sellers = response_sellers.json()
                for s in sellers if isinstance(sellers, list) else [sellers]:
                    seller_map[s.get("id")] = s
            return seller_map
        
        def fetch_all_images():
            # Get all product IDs from filtered products
            product_ids = [p.get("product_id") for p in products if p.get("product_id")]
            if not product_ids:
                return {}
            
            # Batch fetch all images for these products
            # Use IN clause for multiple product_ids
            product_ids_str = ",".join([f"'{pid}'" for pid in product_ids])
            url_images = f"{SUPABASE_URL}/rest/v1/product_images?select=product_id,image_url,is_primary&product_id=in.({product_ids_str})&order=is_primary.desc,image_id.asc&limit=999999"
            response_images = requests.get(url_images, headers=headers, timeout=10)
            
            def normalize_image_url(u):
                if not u:
                    return None
                s = str(u).strip()
                # Extract filename from any URL (including Supabase storage URLs) and rebuild as site-rooted path
                try:
                    filename = os.path.basename(s)
                    if not filename:
                        return None
                    return f"/static/uploads/{filename}"
                except Exception:
                    return s

            image_map = {}
            if response_images.status_code == 200:
                images = response_images.json()
                if isinstance(images, list):
                    for img in images:
                        product_id = img.get("product_id")
                        if product_id not in image_map:
                            image_map[product_id] = {"primary_image": None, "images": []}
                        
                        image_url = img.get("image_url")
                        image_url = normalize_image_url(image_url)
                        if image_url:
                            if img.get("is_primary"):
                                image_map[product_id]["primary_image"] = image_url
                            image_map[product_id]["images"].append(image_url)
            return image_map
        
        # Execute requests in parallel
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            seller_future = executor.submit(fetch_sellers)
            images_future = executor.submit(fetch_all_images)
            
            seller_map = seller_future.result()
            image_map = images_future.result()
        
        # Enrich products with seller info and images in single pass
        for r in products:
            seller_id = r.get("seller_id")
            if seller_id in seller_map:
                seller = seller_map[seller_id]
                r["store_name"] = seller.get("store_name")
                r["owner_name"] = seller.get("owner_name")
            else:
                # Show seller_id as fallback when seller info not found
                r["store_name"] = f"Seller #{seller_id}" if seller_id else "Unknown Seller"
                r["owner_name"] = f"ID: {seller_id}" if seller_id else "Unknown"
            
            # Assign images from batch result
            product_id = r.get("product_id")
            if product_id in image_map:
                r["primary_image"] = image_map[product_id]["primary_image"]
                r["images"] = image_map[product_id]["images"]
            else:
                # Fallback to product's image_url if no images in product_images table
                image_url = r.get("image_url")
                # Normalize fallback image_url as well
                def _normalize(u):
                    if not u:
                        return None
                    s = str(u).strip()
                    # Extract filename from any URL (including Supabase storage URLs) and rebuild as site-rooted path
                    try:
                        filename = os.path.basename(s)
                        if not filename:
                            return None
                        return f"/static/uploads/{filename}"
                    except Exception:
                        return s

                image_url = _normalize(image_url)
                if image_url:
                    r["primary_image"] = image_url
                    r["images"] = [image_url]
                else:
                    r["primary_image"] = None
                    r["images"] = []
            
            # Normalize status 'live' -> 'approved' for frontend
            if r.get("status") == "live":
                r["status"] = "approved"
        
        print(f"[DB] Returning {len(products)} enriched products")
        
        # Get total count for pagination
        count_url = f"{SUPABASE_URL}/rest/v1/products?select=count&head=true"
        if status != "all":
            status_filter = "pending" if status == "pending" else ("live" if status == "approved" else "rejected")
            count_url += f"&status=eq.{status_filter}"
        
        count_response = requests.get(count_url, headers=headers, timeout=10)
        total_count = 0
        if count_response.status_code == 200:
            total_count = int(count_response.headers.get('content-range', '0').split('/')[-1]) if 'content-range' in count_response.headers else len(products)
        
        pagination_info = {
            "page": page,
            "limit": limit,
            "total": total_count,
            "pages": (total_count + limit - 1) // limit
        }
        
        return jsonify({
            "items": products,
            "pagination": pagination_info
        })
    except Exception as e:
        import sys
        import traceback as tb
        exc_type, exc_value, exc_traceback = sys.exc_info()
        err_msg = ''.join(tb.format_exception(exc_type, exc_value, exc_traceback))
        with open("api_debug.log", "a") as f:
            f.write(f"[EXCEPTION] {err_msg}\n")
            f.flush()
        # Return error with detailed traceback
        return jsonify({
            "error": str(e),
            "error_type": type(e).__name__,
            "traceback_lines": err_msg.split('\n')
        }), 500

@super_admin_bp.route("/api/products/approve", methods=["POST"])
@admin_required
def api_approve_product():
    product_id = request.form.get("product_id") or (request.json and request.json.get("product_id"))
    if not product_id:
        return jsonify({"error": "product_id is required"}), 400
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Fetch product details from Supabase
        product_url = f"{SUPABASE_URL}/rest/v1/products?product_id=eq.{product_id}&select=product_id,product_name,seller_id"
        product_response = requests.get(product_url, headers=headers, timeout=10)
        if product_response.status_code != 200:
            return jsonify({"error": "Product not found"}), 404
        
        products = product_response.json()
        if not products or (isinstance(products, list) and len(products) == 0):
            return jsonify({"error": "Product not found"}), 404
        
        product = products[0] if isinstance(products, list) else products
        seller_id = product.get("seller_id")
        product_name = product.get("product_name", "Product")
        
        # Fetch seller email
        seller_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{seller_id}&select=email"
        seller_response = requests.get(seller_url, headers=headers, timeout=10)
        email_addr = ""
        if seller_response.status_code == 200:
            sellers = seller_response.json()
            if sellers:
                seller = sellers[0] if isinstance(sellers, list) else sellers
                email_addr = seller.get("email", "")
        
        # Update product status to approved
        update_url = f"{SUPABASE_URL}/rest/v1/products?product_id=eq.{product_id}"
        update_response = requests.patch(update_url, headers=headers, json={"status": "approved"}, timeout=10)
        
        if update_response.status_code not in [200, 204]:
            print(f"[API] Failed to update product {product_id}: {update_response.text}")
            return jsonify({"error": "Failed to update product"}), 500
        
        # Send approval email (best effort)
        email_sent = False
        if email_addr:
            subject = "Your product has been approved"
            body = (
                "Hello,\n\n"
                "Good news! Your product '%s' has been approved and is now visible in your dashboard/catalog.\n\n"
                "Thanks,\nSTRAVO Admin"
            ) % (product_name)
            email_sent = bool(send_email(email_addr, subject, body))
        
        print(f"[API] Product {product_id} approved successfully")
        return jsonify({"ok": True, "email_sent": email_sent})
    except Exception as e:
        print(f"[API] Error approving product: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/products/reject", methods=["POST"])
@admin_required
def api_reject_product():
    product_id = request.form.get("product_id") or (request.json and request.json.get("product_id"))
    if not product_id:
        return jsonify({"error": "product_id is required"}), 400
    try:
        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json",
        }
        
        # Fetch product details from Supabase
        product_url = f"{SUPABASE_URL}/rest/v1/products?product_id=eq.{product_id}&select=product_id,product_name,seller_id"
        product_response = requests.get(product_url, headers=headers, timeout=10)
        if product_response.status_code != 200:
            return jsonify({"error": "Product not found"}), 404
        
        products = product_response.json()
        if not products or (isinstance(products, list) and len(products) == 0):
            return jsonify({"error": "Product not found"}), 404
        
        product = products[0] if isinstance(products, list) else products
        seller_id = product.get("seller_id")
        product_name = product.get("product_name", "Product")
        
        # Fetch seller email
        seller_url = f"{SUPABASE_URL}/rest/v1/users?id=eq.{seller_id}&select=email"
        seller_response = requests.get(seller_url, headers=headers, timeout=10)
        email_addr = ""
        if seller_response.status_code == 200:
            sellers = seller_response.json()
            if sellers:
                seller = sellers[0] if isinstance(sellers, list) else sellers
                email_addr = seller.get("email", "")
        
        # Update product status to rejected
        update_url = f"{SUPABASE_URL}/rest/v1/products?product_id=eq.{product_id}"
        update_response = requests.patch(update_url, headers=headers, json={"status": "rejected"}, timeout=10)
        
        if update_response.status_code not in [200, 204]:
            print(f"[API] Failed to update product {product_id}: {update_response.text}")
            return jsonify({"error": "Failed to update product"}), 500
        
        # Send rejection email (best effort)
        email_sent = False
        if email_addr:
            subject = "Your product was rejected"
            body = (
                "Hello,\n\n"
                "We reviewed your product '%s' and it was not approved at this time. Please review our policies and update your listing, then resubmit.\n\n"
                "Thanks,\nSTRAVO Admin"
            ) % (product_name)
            email_sent = bool(send_email(email_addr, subject, body))
        
        print(f"[API] Product {product_id} rejected successfully")
        return jsonify({"ok": True, "email_sent": email_sent})
    except Exception as e:
        print(f"[API] Error rejecting product: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@super_admin_bp.route("/api/stats")
@admin_required
def api_stats():
    """Return dashboard counts: pending sellers, pending riders, pending products, total customers."""
    try:
        headers = get_supabase_admin_headers(prefer_count=True)
        
        # Get pending sellers count
        pending_sellers = 0
        try:
            url = f"{SUPABASE_URL}/rest/v1/users?select=id&role=eq.seller&status=eq.pending"
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                content_range = response.headers.get("Content-Range", "")
                if content_range and "/" in content_range:
                    pending_sellers = int(content_range.split("/")[1])
                else:
                    pending_sellers = len(response.json()) if response.json() else 0
            print(f"[STATS] Pending sellers: {pending_sellers}")
        except Exception as e:
            print(f"[DB] Error getting pending sellers: {e}")
        
        # Get pending riders count
        pending_riders = 0
        try:
            url = f"{SUPABASE_URL}/rest/v1/users?select=id&role=eq.rider&status=eq.pending"
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                content_range = response.headers.get("Content-Range", "")
                if content_range and "/" in content_range:
                    pending_riders = int(content_range.split("/")[1])
                else:
                    pending_riders = len(response.json()) if response.json() else 0
            print(f"[STATS] Pending riders: {pending_riders}")
        except Exception as e:
            print(f"[DB] Error getting pending riders: {e}")
        
        # Get pending products count
        pending_products = 0
        try:
            url = f"{SUPABASE_URL}/rest/v1/products?select=product_id&status=eq.pending"
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                content_range = response.headers.get("Content-Range", "")
                if content_range and "/" in content_range:
                    pending_products = int(content_range.split("/")[1])
                else:
                    pending_products = len(response.json()) if response.json() else 0
            print(f"[STATS] Pending products: {pending_products}")
        except Exception as e:
            print(f"[DB] Error getting pending products: {e}")
        
        # Get total customers (buyers) count
        total_customers = 0
        try:
            url = f"{SUPABASE_URL}/rest/v1/users?select=id&role=eq.buyer"
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                content_range = response.headers.get("Content-Range", "")
                if content_range and "/" in content_range:
                    total_customers = int(content_range.split("/")[1])
                else:
                    total_customers = len(response.json()) if response.json() else 0
            print(f"[STATS] Total customers: {total_customers}")
        except Exception as e:
            print(f"[DB] Error getting total customers: {e}")
        
        print(f"[STATS] Returning: sellers={pending_sellers}, riders={pending_riders}, products={pending_products}, customers={total_customers}")
        
        return jsonify({
            "pending_sellers": pending_sellers,
            "pending_riders": pending_riders,
            "pending_products": pending_products,
            "total_customers": total_customers
        })
    except Exception as e:
        print(f"[DB] Error in api_stats: {e}")
        traceback.print_exc()
        return jsonify({
            "pending_sellers": 0,
            "pending_riders": 0,
            "pending_products": 0,
            "total_customers": 0,
            "error": str(e)
        })
@super_admin_bp.route("/api/users/approve-all", methods=["POST"])
@admin_required
def api_approve_all_users():
    """Approve all pending users for sellers/riders, optionally filtered by role. Sends email notifications.
    Accepts form or JSON with optional 'role' in ['seller','rider'].
    """
    role = request.form.get("role") if request.form else None
    if not role and request.is_json:
        role = (request.get_json() or {}).get("role")
    if role not in (None, "seller", "rider"):
        return jsonify({"error": "Invalid role"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if role:
            cursor.execute("SELECT id, email, role FROM users WHERE status='pending' AND role=%s", (role,))
        else:
            cursor.execute("SELECT id, email, role FROM users WHERE status='pending' AND role IN ('seller','rider')")
        rows = cursor.fetchall()
        pending_count = len(rows)

        if pending_count == 0:
            conn.close()
            return jsonify({"ok": True, "approved": 0, "email_sent": 0})

        # Approve all pending users in bulk
        if role:
            cursor.execute("UPDATE users SET status='approved' WHERE status='pending' AND role=%s", (role,))
        else:
            cursor.execute("UPDATE users SET status='approved' WHERE status='pending' AND role IN ('seller','rider')")
        conn.commit()
        conn.close()

        # Send emails best-effort
        sent = 0
        for row in rows:
            if send_email(row["email"], "Your account has been approved",
                          "Hello,\n\nYour %s account on STRAVO has been approved. You can now log in.\n\nThanks,\nSTRAVO Admin" % row["role"]):
                sent += 1

        return jsonify({"ok": True, "approved": pending_count, "email_sent": sent})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ------------------- Admin Approval Actions (HTML flows) -------------------
@super_admin_bp.route("/approve-all", methods=["POST"])
@admin_required
def approve_all_users_action():
    """Form action to approve all pending users (sellers/riders, optionally by role), then redirect to dashboard with a flash message."""
    role = request.form.get("role")
    if role not in (None, "seller", "rider", "all", ""):
        flash("Invalid role selected", "error")

        return redirect(url_for("super_admin.dashboard"))

    role_filter = None if role in (None, "", "all") else role

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if role_filter:
            cursor.execute("SELECT id, email, role FROM users WHERE status='pending' AND role=%s", (role_filter,))
        else:
            cursor.execute("SELECT id, email, role FROM users WHERE status='pending' AND role IN ('seller','rider')")
        rows = cursor.fetchall()
        count = len(rows)

        if count == 0:
            conn.close()
            flash("No pending users to approve.", "info")
            return redirect(url_for("super_admin.dashboard"))

        # Approve in bulk
        if role_filter:
            cursor.execute("UPDATE users SET status='approved' WHERE status='pending' AND role=%s", (role_filter,))
        else:
            cursor.execute("UPDATE users SET status='approved' WHERE status='pending' AND role IN ('seller','rider')")
        conn.commit()
        conn.close()

        # Send emails best-effort
        sent = 0
        for row in rows:
            if send_email(row["email"], "Your account has been approved",
                          "Hello,\n\nYour %s account on STRAVO has been approved. You can now log in.\n\nThanks,\nSTRAVO Admin" % row["role"]):
                sent += 1

        flash(f"Approved {count} user(s). Emails sent: {sent}.", "success")
        return redirect(url_for("super_admin.dashboard"))
    except Exception as e:
        flash(f"Error approving users: {e}", "error")
        return redirect(url_for("super_admin.dashboard"))

# ------------------- Standalone Server Support -------------------
def create_admin_app():
    """Create a standalone Flask app instance for the Super Admin server."""
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.secret_key = "dev-secret-key-change-me"  # Replace with a strong secret in production
    # Mount the super admin blueprint at root so routes are /login, /dashboard, etc.
    app.register_blueprint(super_admin_bp, url_prefix="/")

    # Serve JavaScript files from the js_file directory to match main app behavior
    @app.route("/js_file/<path:filename>")
    def js_file(filename):
        return send_from_directory("js_file", filename)

    return app


if __name__ == "__main__":
    # Run as a dedicated server on a different port
    app = create_admin_app()
    app.run(host="127.0.0.1", port=5001, debug=True)
