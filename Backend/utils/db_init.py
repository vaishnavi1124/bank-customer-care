# Customer-Care-Backend/utils/db_init.py
import asyncio
from db.mysql_conn import get_db_connection

REVOCATION_DDL = """
CREATE TABLE IF NOT EXISTS revoked_tokens (
  jti VARCHAR(64) PRIMARY KEY,
  exp_ts BIGINT NOT NULL,
  revoked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_exp_ts (exp_ts)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CLEANUP_SQL = "DELETE FROM revoked_tokens WHERE exp_ts < UNIX_TIMESTAMP();"

def ensure_db_schema() -> None:
    """Create required tables if they don't exist."""
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(REVOCATION_DDL)
        conn.commit()
    finally:
        cur.close()
        conn.close()

def cleanup_expired_tokens_once() -> int:
    """One-shot cleanup. Returns affected rows count."""
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(CLEANUP_SQL)
        conn.commit()
        return cur.rowcount or 0
    finally:
        cur.close()
        conn.close()

async def run_periodic_cleanup(interval_seconds: int = 3600):
    """Background task to purge expired token rows periodically."""
    while True:
        try:
            cleanup_expired_tokens_once()
        except Exception:
            # Swallow errors; next cycle will try again
            pass
        await asyncio.sleep(interval_seconds)
