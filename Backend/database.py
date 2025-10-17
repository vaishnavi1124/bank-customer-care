import os
import logging
from typing import Optional
from fastapi import Request, HTTPException
from mysql.connector import pooling, Error as MySQLError

logger = logging.getLogger(__name__)

# ----------------------------------------------------------------------
# DB CONFIGURATION
# ----------------------------------------------------------------------
_DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "bank_service"), # Please update your DB_NAME
}

_db_pool = None

def _get_pool():
    """Create or fetch MySQL connection pool."""
    global _db_pool
    if _db_pool is None:
        _db_pool = pooling.MySQLConnectionPool(
            pool_name="web_pool",
            pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
            **_DB_CONFIG
        )
    return _db_pool

def _exec_sql(q: str, params=None, fetch: bool = False):
    """
    Execute an SQL query safely using the connection pool.
    - Use fetch=True if you want results.
    """
    cnx = cur = None
    try:
        cnx = _get_pool().get_connection()
        cur = cnx.cursor(dictionary=True)
        cur.execute(q, params or ())
        if fetch:
            return cur.fetchall()
        cnx.commit()
    except MySQLError as e:
        logger.error(f"MySQL Error: {e}")
        raise RuntimeError(f"MySQL error: {e}")
    finally:
        try:
            if cur:
                cur.close()
            if cnx:
                cnx.close()
        except Exception:
            pass

# ----------------------------------------------------------------------
# AUTHENTICATION: Resolve User ID
# ----------------------------------------------------------------------

def _resolve_uid(request: Request, user_id: Optional[int] = None) -> int:
    """
    Resolve the logged-in user's ID.
    Priority:
      1. Explicit user_id param.
      2. Cookie-based session.
    Raises HTTP 401 if user is not authenticated.
    """

    # 1. If user_id explicitly provided -> trust it
    if isinstance(user_id, int):
        return user_id

    # 2. Check cookies for session-based authentication
    try:
        cookie_user_id = request.cookies.get("user_id")
        if cookie_user_id:
            try:
                return int(cookie_user_id)
            except ValueError:
                raise HTTPException(status_code=401, detail="Invalid user_id in cookie")
    except Exception:
        pass

    # 3. If still missing, reject request
    raise HTTPException(status_code=401, detail="Not authenticated (user_id missing)")

# ----------------------------------------------------------------------
# DATABASE INIT (ONE-TIME SCHEMA ENSURE)
# ----------------------------------------------------------------------

def _ensure_tables():
    """
    Ensures that required tables exist in the database.
    """
    logger.info("Checking required tables...")

    # Create customer table (must be created first due to dependencies)
    _exec_sql("""
        CREATE TABLE IF NOT EXISTS `customer` (
          `customer_id` int NOT NULL AUTO_INCREMENT,
          `full_name` varchar(100) DEFAULT NULL,
          `dob` date DEFAULT NULL,
          `gender` varchar(10) DEFAULT NULL,
          `email` varchar(100) DEFAULT NULL,
          `phone` varchar(15) DEFAULT NULL,
          `address` text,
          `aadhaar_number` varchar(12) DEFAULT NULL,
          `pan_number` varchar(10) DEFAULT NULL,
          `kyc_status` enum('Verified','Pending') DEFAULT 'Pending',
          PRIMARY KEY (`customer_id`),
          UNIQUE KEY `email` (`email`),
          UNIQUE KEY `aadhaar_number` (`aadhaar_number`),
          UNIQUE KEY `pan_number` (`pan_number`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """)

    # Create account table
    _exec_sql("""
        CREATE TABLE IF NOT EXISTS `account` (
          `account_number` varchar(20) NOT NULL,
          `customer_id` int DEFAULT NULL,
          `account_type` enum('Savings','Current','FD','RD') DEFAULT NULL,
          `balance` decimal(15,2) DEFAULT NULL,
          `account_status` enum('Active','Dormant','Closed') DEFAULT NULL,
          `opened_on` date DEFAULT NULL,
          `branch_name` varchar(100) DEFAULT NULL,
          PRIMARY KEY (`account_number`),
          KEY `customer_id` (`customer_id`),
          CONSTRAINT `account_ibfk_1` FOREIGN KEY (`customer_id`) REFERENCES `customer` (`customer_id`) ON DELETE CASCADE ON UPDATE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """)

    # Create authentication table
    _exec_sql("""
        CREATE TABLE IF NOT EXISTS `authentication` (
          `auth_id` int NOT NULL AUTO_INCREMENT,
          `customer_id` int DEFAULT NULL,
          `username` varchar(50) DEFAULT NULL,
          `password_hash` varchar(255) DEFAULT NULL,
          `otp` varchar(10) DEFAULT NULL,
          `last_login` datetime DEFAULT NULL,
          `is_verified` tinyint(1) DEFAULT '0',
          PRIMARY KEY (`auth_id`),
          UNIQUE KEY `username` (`username`),
          KEY `customer_id` (`customer_id`),
          CONSTRAINT `authentication_ibfk_1` FOREIGN KEY (`customer_id`) REFERENCES `customer` (`customer_id`) ON DELETE CASCADE ON UPDATE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """)
    
    # Create loan table
    _exec_sql("""
        CREATE TABLE IF NOT EXISTS `loan` (
          `loan_id` int NOT NULL AUTO_INCREMENT,
          `customer_id` int DEFAULT NULL,
          `loan_type` enum('Home','Personal','Education','Vehicle') DEFAULT NULL,
          `loan_amount` decimal(15,2) DEFAULT NULL,
          `interest_rate` decimal(5,2) DEFAULT NULL,
          `tenure_months` int DEFAULT NULL,
          `emi_amount` decimal(15,2) DEFAULT NULL,
          `loan_status` enum('Applied','Approved','Rejected','Closed') DEFAULT NULL,
          `start_date` date DEFAULT NULL,
          `end_date` date DEFAULT NULL,
          PRIMARY KEY (`loan_id`),
          KEY `customer_id` (`customer_id`),
          CONSTRAINT `loan_ibfk_1` FOREIGN KEY (`customer_id`) REFERENCES `customer` (`customer_id`) ON DELETE CASCADE ON UPDATE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """)

    # Create transaction table
    _exec_sql("""
        CREATE TABLE IF NOT EXISTS `transaction` (
          `transaction_id` int NOT NULL AUTO_INCREMENT,
          `account_number` varchar(20) DEFAULT NULL,
          `transaction_type` enum('Credit','Debit') DEFAULT NULL,
          `amount` decimal(15,2) DEFAULT NULL,
          `timestamp` datetime DEFAULT CURRENT_TIMESTAMP,
          `description` varchar(255) DEFAULT NULL,
          `balance_after` decimal(15,2) DEFAULT NULL,
          PRIMARY KEY (`transaction_id`),
          KEY `account_number` (`account_number`),
          CONSTRAINT `transaction_ibfk_1` FOREIGN KEY (`account_number`) REFERENCES `account` (`account_number`) ON DELETE CASCADE ON UPDATE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """)
    
    # Create complaint_registration table
    _exec_sql("""
        CREATE TABLE IF NOT EXISTS `complaint_registration` (
          `complaint_id` int NOT NULL AUTO_INCREMENT,
          `customer_id` int DEFAULT NULL,
          `account_number` varchar(255) DEFAULT NULL,
          `complaint_description` text,
          `status` enum('Open','Closed') DEFAULT 'Open',
          `registered_on` datetime DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (`complaint_id`),
          KEY `customer_id` (`customer_id`),
          CONSTRAINT `complaint_registration_ibfk_1` FOREIGN KEY (`customer_id`) REFERENCES `customer` (`customer_id`) ON DELETE CASCADE ON UPDATE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """)
    
    logger.info("Tables ensured successfully.")

# Example of how to run it (optional)
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        # This will initialize the pool and create tables if they don't exist
        _ensure_tables()
        print("Database tables check/creation complete.")
    except Exception as e:
        print(f"An error occurred: {e}")