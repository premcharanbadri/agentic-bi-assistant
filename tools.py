import os
import psycopg2
import difflib
from typing import List, Optional
from langchain_core.tools import tool

# --- HELPER FUNCTION ---
def _get_db_connection():
    """Establishes a secure connection to the cloud PostgreSQL database."""
    # Ensure SSL is required for network security compliance
    return psycopg2.connect(os.environ["DATABASE_URL"], sslmode='require')

# --- TOOL 1: SCHEMA EXPLORER ---
@tool
def list_and_describe_tables(table_names: Optional[List[str]] = None) -> str:
    """
    Use this tool to explore the database schema.
    If table_names is None, it returns a list of all tables in the database.
    If table_names is provided, it returns the exact column names and data types for those specific tables.
    """
    try:
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        if not table_names:
            # Fetch all user-defined tables in the public schema
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """)
            tables = [row[0] for row in cursor.fetchall()]
            conn.close()
            return f"Available tables: {', '.join(tables)}"
        
        else:
            # Fetch specific columns for the requested tables
            schema_info = []
            for table in table_names:
                # Parameterized query to prevent SQL injection in the tool itself
                cursor.execute("""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_name = %s
                """, (table,))
                columns = cursor.fetchall()
                if columns:
                    col_strings = [f"{col[0]} ({col[1]})" for col in columns]
                    schema_info.append(f"Table '{table}': " + ", ".join(col_strings))
                else:
                    schema_info.append(f"Table '{table}' not found or has no columns.")
            
            conn.close()
            return "\n".join(schema_info)
            
    except Exception as e:
        return f"Database Error: {str(e)}"

# --- TOOL 2: DATA PROFILER ---
@tool
def get_data_profile(table_name: str, limit: int = 3) -> str:
    """
    Use this tool to see a small sample of actual data from a specific table.
    This helps you understand data formatting (e.g., date formats, uppercase vs lowercase) 
    before writing your final SQL query.
    """
    try:
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        # Security: Hard-validate table name to prevent injection via the tool string
        cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
        valid_tables = [row[0] for row in cursor.fetchall()]
        
        if table_name not in valid_tables:
            return f"Error: '{table_name}' is not a valid table."

        # Fetch sample rows
        cursor.execute(f"SELECT * FROM {table_name} LIMIT {limit}")
        rows = cursor.fetchall()
        
        # Fetch column names for context
        column_names = [desc[0] for desc in cursor.description]
        conn.close()
        
        result = f"Sample data for {table_name}:\nColumns: {column_names}\nRows:\n"
        for row in rows:
            result += f"{row}\n"
            
        return result
        
    except Exception as e:
        return f"Database Error: {str(e)}"

# --- TOOL 3: FUZZY ENTITY RESOLVER ---
@tool
def resolve_fuzzy_entities(search_term: str) -> str:
    """
    Use this tool when you are unsure of the exact spelling of a person's name in the database.
    Pass in the misspelled name, and it will return the closest exact database matches.
    """
    try:
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        # Dynamically pull all employee and customer names to build our lookup dictionary
        cursor.execute("SELECT first_name, last_name FROM employee")
        employees = [f"{row[0]} {row[1]}" for row in cursor.fetchall()]
        
        cursor.execute("SELECT first_name, last_name FROM customer")
        customers = [f"{row[0]} {row[1]}" for row in cursor.fetchall()]
        
        conn.close()
        
        all_entities = employees + customers
        
        # Use Python's built-in difflib to find the closest matches
        closest_matches = difflib.get_close_matches(search_term, all_entities, n=3, cutoff=0.4)
        
        if closest_matches:
            return f"Closest matches found in database: {', '.join(closest_matches)}"
        else:
            return f"No close matches found for '{search_term}'."
            
    except Exception as e:
        return f"Database Error: {str(e)}"