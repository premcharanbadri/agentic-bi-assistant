import sqlite3
import os

# Path to the SQLite database file based on your directory structure
db_path = os.path.join("ChinookDatabase", "DataSources", "Chinook_Sqlite.sqlite")

def extract_database_schema(database_path):
    if not os.path.exists(database_path):
        print(f"Error: Database file not found at {database_path}")
        print("Please check your current working directory.")
        return

    # Connect to the local SQLite database
    conn = sqlite3.connect(database_path)
    cursor = conn.cursor()

    # Query to fetch all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    schema_info = []
    
    print("--- Extracting Database Schema ---")
    for table in tables:
        table_name = table[0]
        # Skip internal sqlite system tables if any exist
        if table_name.startswith("sqlite_"):
            continue
            
        schema_info.append(f"Table: {table_name}")
        
        # Query to get column info for each table: (cid, name, type, notnull, dflt_value, pk)
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        
        for col in columns:
            col_name = col[1]
            col_type = col[2]
            is_pk = "PRIMARY KEY" if col[5] == 1 else ""
            schema_info.append(f"  - {col_name} ({col_type}) {is_pk}".strip())
        
        schema_info.append("") # Add a blank line between tables

    conn.close()
    
    # Save the schema text to a local file for easy retrieval
    with open("database_schema.txt", "w") as f:
        f.write("\n".join(schema_info))
        
    print("Schema successfully extracted and saved to 'database_schema.txt'!")
    print("\nGenerated Schema Preview:")
    print("\n".join(schema_info[:20])) # Print the first 20 lines as a preview

if __name__ == "__main__":
    extract_database_schema(db_path)