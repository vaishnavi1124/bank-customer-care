# Customer-Care-Backend/utils/token_revocation.py
from typing import Optional
from db.mysql_conn import get_db_connection

def revoke_jti(jti: str, exp_ts: int) -> None:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT IGNORE INTO revoked_tokens (jti, exp_ts) VALUES (%s, %s)",
            (jti, int(exp_ts))
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()

def is_revoked(jti: Optional[str]) -> bool:
    if not jti:
        return True  # no jti? treat as invalid
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT 1 FROM revoked_tokens WHERE jti = %s LIMIT 1", (jti,))
        return cur.fetchone() is not None
    finally:
        cur.close()
        conn.close()
