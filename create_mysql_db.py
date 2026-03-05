"""
Script tạo database MySQL
"""
import pymysql
import os
import sys
from dotenv import load_dotenv

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

def create_mysql_database():
    # Lấy thông tin từ DATABASE_URL
    database_url = os.getenv("DATABASE_URL", "mysql+pymysql://root:@localhost:3306/room_booking")
    
    # Parse URL
    # Format: mysql+pymysql://username:password@host:port/database
    try:
        parts = database_url.replace("mysql+pymysql://", "").split("@")
        user_pass = parts[0].split(":")
        username = user_pass[0]
        password = user_pass[1] if len(user_pass) > 1 else ""
        
        host_db = parts[1].split("/")
        host_port = host_db[0].split(":")
        host = host_port[0]
        port = int(host_port[1]) if len(host_port) > 1 else 3306
        database = host_db[1]
        
        print(f"Ket noi MySQL:")
        print(f"   Host: {host}:{port}")
        print(f"   User: {username}")
        print(f"   Database: {database}")
        print()
        
        # Kết nối MySQL (không chỉ định database)
        connection = pymysql.connect(
            host=host,
            port=port,
            user=username,
            password=password,
            charset='utf8mb4'
        )
        
        cursor = connection.cursor()
        
        # Tạo database nếu chưa tồn tại
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print(f"[OK] Database '{database}' da duoc tao hoac da ton tai")
        
        # Kiểm tra database
        cursor.execute("SHOW DATABASES")
        databases = cursor.fetchall()
        print(f"\nDanh sach databases:")
        for db in databases:
            marker = "=>" if db[0] == database else "  "
            print(f"   {marker} {db[0]}")
        
        cursor.close()
        connection.close()
        
        print(f"\n[OK] Hoan tat! Bay gio chay:")
        print(f"   python create_sample_data.py")
        
    except Exception as e:
        print(f"[ERROR] Loi: {e}")
        print(f"\nHuong dan:")
        print(f"   1. Dam bao MySQL dang chay")
        print(f"   2. Kiem tra thong tin trong file .env")
        print(f"   3. Cap nhat DATABASE_URL voi username/password dung")

if __name__ == "__main__":
    create_mysql_database()
