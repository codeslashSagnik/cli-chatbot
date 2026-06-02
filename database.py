"""Database setup, seeding, and query execution for company chatbot."""
import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent / "company.db"

# Sample employee data
SEED_DATA = {
    "employees": [
        (1, "Alice Johnson", "1990-03-15"),
        (2, "Bob Smith", "1985-07-22"),
        (3, "Carol White", "1992-11-08"),
        (4, "David Lee", "1988-05-30"),
        (5, "Eve Martinez", "1995-09-12"),
        (6, "Frank Chen", "1987-01-19"),
    ],
    "hr": [
        (1, "Software Engineer", 95000),
        (2, "Product Manager", 110000),
        (3, "Data Analyst", 85000),
        (4, "DevOps Engineer", 105000),
        (5, "UX Designer", 90000),
        (6, "Finance Manager", 100000),
    ],
    "admin": [
        (1, "Laptop (Dell XPS 13)"),
        (1, "Monitor (27-inch LG)"),
        (2, "Laptop (MacBook Pro)"),
        (3, "Laptop (ThinkPad X1)"),
        (4, "Server Access"),
        (5, "Design Workstation"),
        (6, "Office Phone"),
    ],
}

def init_database():
    """Create database schema and seed with sample data."""
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    # Create tables
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Employee (
        eid INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        dob TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS HR (
        eid INTEGER NOT NULL,
        role TEXT NOT NULL,
        salary REAL NOT NULL,
        FOREIGN KEY(eid) REFERENCES Employee(eid)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Admin (
        eid INTEGER NOT NULL,
        asset TEXT NOT NULL,
        FOREIGN KEY(eid) REFERENCES Employee(eid)
    )
    """)

    # Clear existing data
    cursor.execute("DELETE FROM Admin")
    cursor.execute("DELETE FROM HR")
    cursor.execute("DELETE FROM Employee")

    # Seed data
    cursor.executemany("INSERT INTO Employee (eid, name, dob) VALUES (?, ?, ?)", SEED_DATA["employees"])
    cursor.executemany("INSERT INTO HR (eid, role, salary) VALUES (?, ?, ?)", SEED_DATA["hr"])
    cursor.executemany("INSERT INTO Admin (eid, asset) VALUES (?, ?)", SEED_DATA["admin"])

    conn.commit()
    conn.close()
    print(f"✓ Database initialized at {DB_PATH}")

def execute_query(sql: str) -> list:
    """Execute a SQL query and return results."""
    try:
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(sql)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    except sqlite3.Error as e:
        raise RuntimeError(f"Database error: {e}")

def get_schema() -> str:
    """Return schema description for LLM."""
    return """
Database Schema:

1. Employee Table:
   - eid (INTEGER, PRIMARY KEY): Employee ID
   - name (TEXT): Employee name
   - dob (TEXT): Date of birth (YYYY-MM-DD format)

2. HR Table:
   - eid (INTEGER): Employee ID (Foreign Key)
   - role (TEXT): Job role/position
   - salary (REAL): Annual salary in USD

3. Admin Table:
   - eid (INTEGER): Employee ID (Foreign Key)
   - asset (TEXT): Assigned company asset or equipment

Example data:
- Employee 1: Alice Johnson, born 1990-03-15
- Employee 2: Bob Smith, born 1985-07-22
- etc.

Sample valid queries:
- SELECT COUNT(*) FROM Employee;
- SELECT e.name, h.role FROM Employee e JOIN HR h ON e.eid = h.eid;
- SELECT e.name, a.asset FROM Employee e JOIN Admin a ON e.eid = a.eid;
"""

if __name__ == "__main__":
    init_database()
