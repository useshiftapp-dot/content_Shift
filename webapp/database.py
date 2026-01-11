"""
Shift Content Web App - Database Module
SQLite database for storing content history.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

DATABASE_PATH = Path(__file__).parent / "shift_content.db"


def init_db():
    """Initialize the database with required tables."""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            input_text TEXT NOT NULL,
            content_type TEXT NOT NULL,
            generated_tweets TEXT,
            status TEXT DEFAULT 'pending',
            typefully_draft_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            published_at TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()


def add_content(input_text: str, content_type: str, generated_tweets: List[str]) -> int:
    """Add a new content entry. Returns the ID."""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO content (input_text, content_type, generated_tweets, status)
        VALUES (?, ?, ?, 'pending')
    """, (input_text, content_type, json.dumps(generated_tweets)))
    
    content_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return content_id


def update_content_status(content_id: int, status: str, draft_id: Optional[str] = None):
    """Update the status of a content entry."""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    if status == 'published' and draft_id:
        cursor.execute("""
            UPDATE content 
            SET status = ?, typefully_draft_id = ?, published_at = ?
            WHERE id = ?
        """, (status, draft_id, datetime.now().isoformat(), content_id))
    else:
        cursor.execute("""
            UPDATE content SET status = ? WHERE id = ?
        """, (status, content_id))
    
    conn.commit()
    conn.close()


def delete_content(content_id: int):
    """Delete a content entry."""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM content WHERE id = ?", (content_id,))
    
    conn.commit()
    conn.close()


def get_history(limit: int = 20) -> List[Dict]:
    """Get recent content history."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, input_text, content_type, generated_tweets, status, 
               typefully_draft_id, created_at, published_at
        FROM content
        ORDER BY created_at DESC
        LIMIT ?
    """, (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for row in rows:
        item = dict(row)
        if item['generated_tweets']:
            item['generated_tweets'] = json.loads(item['generated_tweets'])
        result.append(item)
    
    return result


def get_content_by_id(content_id: int) -> Optional[Dict]:
    """Get a specific content entry by ID."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM content WHERE id = ?", (content_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        item = dict(row)
        if item['generated_tweets']:
            item['generated_tweets'] = json.loads(item['generated_tweets'])
        return item
    return None


def get_queue_count() -> int:
    """Get the number of items currently in the queue."""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM content WHERE status = 'queued'")
        count = cursor.fetchone()[0]
        conn.close()
        return count
    except Exception:
        return 0


def get_queued_items() -> List[Dict]:
    """Get all queued items ordered by creation time."""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, content_type, created_at, input_text 
            FROM content 
            WHERE status = 'queued' 
            ORDER BY created_at ASC
        """)
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    except Exception:
        return []
    
def get_next_queued_item() -> Optional[Dict]:
    """Get the oldest item with 'queued' status."""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM content 
            WHERE status = 'queued' 
            ORDER BY created_at ASC 
            LIMIT 1
        """)
        row = cursor.fetchone()
        conn.close()
        
        if row:
            item = dict(row)
            if item['generated_tweets']:
                item['generated_tweets'] = json.loads(item['generated_tweets'])
            return item
        return None
    except Exception:
        return None


# Initialize database on module load
init_db()
