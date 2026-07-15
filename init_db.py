import pymysql

from app.database import MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE


def init_database():
    conn = pymysql.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    cursor.close()
    conn.close()
    print(f"Database '{MYSQL_DATABASE}' ensured.")

    from app.database import engine, Base
    from app.models import User, ChatSession, ChatMessage
    Base.metadata.create_all(bind=engine)
    print("All tables created.")


if __name__ == "__main__":
    init_database()
