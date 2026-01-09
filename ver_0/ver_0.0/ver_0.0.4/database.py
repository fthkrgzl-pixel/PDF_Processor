import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DB_PATH = Path("processing.db")

def init_db():
    """Initialize the SQLite database with the required schema."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS processing_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL,
            file_name TEXT NOT NULL,
            file_size INTEGER,
            status TEXT NOT NULL,
            method TEXT,
            model_used TEXT,
            pages_count INTEGER,
            processing_time_seconds REAL,
            error_message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Create indexes for faster querying
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_status ON processing_jobs(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON processing_jobs(created_at)")
        
        conn.commit()
        logger.info(f"Database initialized at {DB_PATH}")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
    finally:
        if conn:
            conn.close()

def add_job(file_path: str, file_name: str, file_size: int, status: str = "pending", method: str = None, model: str = None) -> int:
    """Add a new job to the database and return its ID."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO processing_jobs (file_path, file_name, file_size, status, method, model_used)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (file_path, file_name, file_size, status, method, model))
        
        job_id = cursor.lastrowid
        conn.commit()
        return job_id
    except Exception as e:
        logger.error(f"Failed to add job: {e}")
        return -1
    finally:
        if conn:
            conn.close()

def update_job_status(job_id: int, status: str, **kwargs):
    """Update the status and other fields of a job."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        updates = ["status = ?", "updated_at = CURRENT_TIMESTAMP"]
        values = [status]
        
        for key, value in kwargs.items():
            updates.append(f"{key} = ?")
            values.append(value)
            
        values.append(job_id)
        
        query = f"UPDATE processing_jobs SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, values)
        conn.commit()
    except Exception as e:
        logger.error(f"Failed to update job {job_id}: {e}")
    finally:
        if conn:
            conn.close()

def get_jobs(limit: int = 50) -> pd.DataFrame:
    """Retrieve the most recent jobs as a pandas DataFrame."""
    try:
        import pandas as pd
        conn = sqlite3.connect(DB_PATH)
        query = "SELECT * FROM processing_jobs ORDER BY created_at DESC LIMIT ?"
        df = pd.read_sql_query(query, conn, params=(limit,))
        return df
    except Exception as e:
        logger.error(f"Failed to fetch jobs: {e}")
        import pandas as pd
        return pd.DataFrame()
    finally:
        if conn:
            conn.close()

def get_stats() -> Dict[str, Any]:
    """Retrieve aggregate statistics."""
    stats = {
        "total_jobs": 0,
        "completed": 0,
        "failed": 0,
        "avg_time": 0.0
    }
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM processing_jobs")
        stats["total_jobs"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM processing_jobs WHERE status = 'done'")
        stats["completed"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM processing_jobs WHERE status = 'failed'")
        stats["failed"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT AVG(processing_time_seconds) FROM processing_jobs WHERE status = 'done'")
        avg_time = cursor.fetchone()[0]
        stats["avg_time"] = avg_time if avg_time else 0.0
        
        return stats
    except Exception as e:
        logger.error(f"Failed to fetch stats: {e}")
        return stats
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    # Test initialization
    init_db()
