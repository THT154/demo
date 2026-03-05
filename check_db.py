"""
Script kiểm tra kết nối MySQL database
"""
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

def check_database():
    database_url = os.getenv("DATABASE_URL")
    
    if not database_url:
        print("❌ Không tìm thấy DATABASE_URL trong file .env")
        print("\n💡 Tạo file .env với nội dung:")
        print("DATABASE_URL=mysql+pymysql://root:password@localhost:3306/room_booking")
        return
    
    if not database_url.startswith("mysql"):
        print("❌ DATABASE_URL phải là MySQL connection string")
        print("Ví dụ: mysql+pymysql://root:password@localhost:3306/room_booking")
        return
    
    # Ẩn password trong log
    safe_url = database_url
    if '@' in database_url:
        parts = database_url.split('@')
        user_pass = parts[0].split('://')[-1]
        if ':' in user_pass:
            username = user_pass.split(':')[0]
            safe_url = database_url.replace(user_pass, f"{username}:***")
    
    print("🔍 Kiểm tra kết nối MySQL...")
    print(f"📊 Database URL: {safe_url}")
    print()
    
    try:
        # Tạo engine
        engine = create_engine(
            database_url, 
            echo=False, 
            pool_pre_ping=True,
            pool_recycle=3600
        )
        
        # Test kết nối
        with engine.connect() as conn:
            result = conn.execute(text("SELECT VERSION()"))
            version = result.fetchone()[0]
            print(f"✅ Kết nối MySQL thành công!")
            print(f"   Version: {version}")
            
            # Kiểm tra database hiện tại
            result = conn.execute(text("SELECT DATABASE()"))
            current_db = result.fetchone()[0]
            print(f"   Database: {current_db}")
            
            # Kiểm tra character set
            result = conn.execute(text("SELECT @@character_set_database, @@collation_database"))
            charset, collation = result.fetchone()
            print(f"   Charset: {charset}")
            print(f"   Collation: {collation}")
            
            # Kiểm tra tables
            result = conn.execute(text("SHOW TABLES"))
            tables = result.fetchall()
            print(f"\n📋 Tables ({len(tables)}):")
            if tables:
                for table in tables:
                    # Đếm số records
                    count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table[0]}"))
                    count = count_result.fetchone()[0]
                    print(f"   - {table[0]}: {count} records")
            else:
                print("   (Chưa có table nào)")
        
        # Kiểm tra dữ liệu chi tiết nếu có tables
        if tables:
            from main import SessionLocal, Account, Room, RoomBooking
            db = SessionLocal()
            try:
                accounts = db.query(Account).count()
                rooms = db.query(Room).count()
                bookings = db.query(RoomBooking).count()
                
                print(f"\n📊 Thống kê dữ liệu:")
                print(f"   - Accounts: {accounts}")
                print(f"   - Rooms: {rooms}")
                print(f"   - Bookings: {bookings}")
                
                if accounts > 0:
                    # Hiển thị admin accounts
                    admins = db.query(Account).filter(Account.role == "admin").all()
                    if admins:
                        print(f"\n👤 Admin accounts:")
                        for admin in admins:
                            print(f"   - {admin.username} ({admin.fullname or 'N/A'})")
                
                if accounts == 0:
                    print(f"\n💡 Chạy lệnh sau để tạo dữ liệu:")
                    print(f"   python create_sample_data.py")
            finally:
                db.close()
        else:
            print(f"\n💡 Chạy lệnh sau để tạo tables và dữ liệu:")
            print(f"   python create_sample_data.py")
        
        print(f"\n✅ Kiểm tra hoàn tất!")
                
    except Exception as e:
        print(f"❌ Lỗi kết nối: {e}")
        print(f"\n💡 Hướng dẫn khắc phục:")
        print(f"   1. Đảm bảo MySQL Server đang chạy")
        print(f"   2. Kiểm tra username/password trong file .env")
        print(f"   3. Kiểm tra host và port (mặc định: localhost:3306)")
        print(f"   4. Chạy: python create_mysql_db.py để tạo database")
        print(f"\n📝 Kiểm tra MySQL service:")
        print(f"   Windows: services.msc → tìm MySQL")
        print(f"   Linux: sudo systemctl status mysql")

if __name__ == "__main__":
    check_database()
