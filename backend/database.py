import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Any

DB_PATH = os.path.join(os.path.dirname(__file__), "test_history.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database with the required table"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS test_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        endpoint TEXT NOT NULL,
        method TEXT NOT NULL,
        testing_level TEXT NOT NULL,
        summary TEXT NOT NULL,
        test_cases TEXT NOT NULL
    )
    ''')
    
    conn.commit()
    conn.close()
    print(f"✅ Database initialized at {DB_PATH}")

def save_test_result(endpoint: str, method: str, testing_level: str, summary: Dict, test_cases: List[Dict]) -> int:
    """Save a test execution result to the database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    timestamp = datetime.now().isoformat()
    
    cursor.execute(
        'INSERT INTO test_history (timestamp, endpoint, method, testing_level, summary, test_cases) VALUES (?, ?, ?, ?, ?, ?)',
        (
            timestamp,
            endpoint,
            method,
            testing_level,
            json.dumps(summary),
            json.dumps(test_cases)
        )
    )
    
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id

def get_all_history(limit: int = 50) -> List[Dict]:
    """Get all test history, ordered by most recent first"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM test_history ORDER BY id DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    
    history = []
    for row in rows:
        history.append({
            "id": row["id"],
            "timestamp": row["timestamp"],
            "endpoint": row["endpoint"],
            "method": row["method"],
            "testing_level": row["testing_level"],
            "summary": json.loads(row["summary"]),
            "test_cases": json.loads(row["test_cases"])
        })
    
    conn.close()
    return history

def delete_history_item(item_id: int) -> bool:
    """Delete a specific history item"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM test_history WHERE id = ?', (item_id,))
    deleted = cursor.rowcount > 0
    
    conn.commit()
    conn.close()
    return deleted

def clear_all_history() -> int:
    """Clear all history"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM test_history')
    count = cursor.rowcount
    
    conn.commit()
    conn.close()
    return count
