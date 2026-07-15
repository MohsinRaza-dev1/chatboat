"""
Initialize MySQL database for production.
Parses DATABASE_URL (mysql+pymysql://user:pass@host:port/dbname)
and creates the database if it doesn't exist.
"""
import os
import re
import pymysql


def init_database():
    db_url = os.environ.get("DATABASE_URL", "")
    if not db_url or not db_url.startswith("mysql"):
        print("DATABASE_URL not set or not MySQL. Skipping DB init.")
        return

    # Parse mysql+pymysql://user:password@host:port/dbname
    match = re.match(r"mysql\+?\w*://([^:]+):([^@]+)@([^:]+):?(\d*)/([^?]+)", db_url)
    if not match:
        print(f"Could not parse DATABASE_URL: {db_url}")
        return

    user, password, host, port_str, dbname = match.groups()
    port = int(port_str) if port_str else 3306

    conn = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
    )
    cursor = conn.cursor()
    cursor.execute(
        f"CREATE DATABASE IF NOT EXISTS `{dbname}` "
        f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    cursor.close()
    conn.close()
    print(f"Database '{dbname}' ensured.")

    from app.database import engine, Base
    from app.models import User, ChatSession, ChatMessage
    Base.metadata.create_all(bind=engine)
    print("All tables created.")


if __name__ == "__main__":
    init_database()
