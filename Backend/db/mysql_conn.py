# Customer-Care-Backend\db\mysql_conn.py
import mysql.connector
from config import DB_CONFIG


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)
