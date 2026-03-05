"""
Script khởi tạo database cơ bản
"""
from main import Base, engine, SessionLocal, Account, Room, get_password_hash

def init_database():
    # Tạo tables
    Base.metadata.create_all(bind=engine)
    print("✅ Đã tạo database tables")
    
    db = SessionLocal()
    
    try:
        # Kiểm tra admin đã tồn tại chưa
        existing_admin = db.query(Account).filter(Account.username == "admin").first()
        if existing_admin:
            print("ℹ️  Admin đã tồn tại")
        else:
            # Tạo admin
            admin = Account(
                username="admin",
                email="admin@example.com",
                password=get_password_hash("admin123"),
                role="admin",
                fullname="Administrator"
            )
            db.add(admin)
            db.commit()
            print("✅ Đã tạo tài khoản admin")
            print("   Username: admin")
            print("   Password: admin123")
        
        # Kiểm tra phòng đã tồn tại chưa
        existing_rooms = db.query(Room).count()
        if existing_rooms > 0:
            print(f"ℹ️  Đã có {existing_rooms} phòng trong database")
        else:
            # Tạo một vài phòng mẫu
            rooms = [
                Room(room_code="A101", room_name="Phòng học 101", capacity=50, 
                     building="Tòa A", floor="Tầng 1", status="active"),
                Room(room_code="A102", room_name="Phòng học 102", capacity=40, 
                     building="Tòa A", floor="Tầng 1", status="active"),
                Room(room_code="B101", room_name="Phòng hội thảo", capacity=100, 
                     building="Tòa B", floor="Tầng 1", status="active"),
            ]
            for room in rooms:
                db.add(room)
            db.commit()
            print(f"✅ Đã tạo {len(rooms)} phòng mẫu")
        
        print("\n🎉 Khởi tạo database thành công!")
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    init_database()
