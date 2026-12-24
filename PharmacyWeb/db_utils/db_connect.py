import os

import mysql.connector
from dotenv import load_dotenv

# Load variables from the project-root .env file, if present.
load_dotenv()


def get_db_connection():
    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "Pharmacy"),
        )
    except mysql.connector.Error as error:
        print("DB connection error:", error)
        return None
