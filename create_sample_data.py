"""
Script tạo dữ liệu mẫu cho hệ thống Room Booking
"""
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from main import (
    engine, SessionLocal, Base, 
    Account, Room, RoomBooking,
    get_password_hash
)

def create_sample_data():
    # Tạo tables
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # Xóa dữ liệu cũ nếu có
        db.query(RoomBooking).delete()
        db.query(Room).delete()
        db.query(Account).delete()
        db.commit()
        
        print("🗑️  Đã xóa dữ liệu cũ")
        
        # ============= TẠO TÀI KHOẢN =============
        print("\n👤 Tạo tài khoản...")
        
        # Admin
        admin = Account(
            username="admin",
            email="admin@example.com",
            password=get_password_hash("admin123"),
            role="admin",
            fullname="Quản trị viên",
            gender="Nam",
            phone="0901234567"
        )
        db.add(admin)
        
        # Users
        users_data = [
            {
                "username": "nguyenvana",
                "email": "nguyenvana@example.com",
                "password": "123456",
                "fullname": "Nguyễn Văn A",
                "gender": "Nam",
                "phone": "0912345678"
            },
            {
                "username": "tranthib",
                "email": "tranthib@example.com",
                "password": "123456",
                "fullname": "Trần Thị B",
                "gender": "Nữ",
                "phone": "0923456789"
            },
            {
                "username": "levanc",
                "email": "levanc@example.com",
                "password": "123456",
                "fullname": "Lê Văn C",
                "gender": "Nam",
                "phone": "0934567890"
            },
            {
                "username": "phamthid",
                "email": "phamthid@example.com",
                "password": "123456",
                "fullname": "Phạm Thị D",
                "gender": "Nữ",
                "phone": "0945678901"
            }
        ]
        
        users = []
        for user_data in users_data:
            user = Account(
                username=user_data["username"],
                email=user_data["email"],
                password=get_password_hash(user_data["password"]),
                role="user",
                fullname=user_data["fullname"],
                gender=user_data["gender"],
                phone=user_data["phone"]
            )
            db.add(user)
            users.append(user)
        
        db.commit()
        print(f"✅ Đã tạo {len(users) + 1} tài khoản")
        
        # ============= TẠO PHÒNG =============
        print("\n🏢 Tạo phòng...")
        
        rooms_data = [
            {
                "room_code": "A101",
                "room_name": "Phòng học lý thuyết 1",
                "capacity": 50,
                "building": "Tòa A",
                "floor": "Tầng 1",
                "equipment": "Máy chiếu, Bảng thông minh, Điều hòa",
                "status": "active"
            },
            {
                "room_code": "A102",
                "room_name": "Phòng học lý thuyết 2",
                "capacity": 40,
                "building": "Tòa A",
                "floor": "Tầng 1",
                "equipment": "Máy chiếu, Bảng trắng, Điều hòa",
                "status": "active"
            },
            {
                "room_code": "A201",
                "room_name": "Phòng thực hành máy tính 1",
                "capacity": 30,
                "building": "Tòa A",
                "floor": "Tầng 2",
                "equipment": "30 máy tính, Máy chiếu, Điều hòa",
                "status": "active"
            },
            {
                "room_code": "B101",
                "room_name": "Phòng hội thảo",
                "capacity": 100,
                "building": "Tòa B",
                "floor": "Tầng 1",
                "equipment": "Hệ thống âm thanh, Máy chiếu, Bục phát biểu",
                "status": "active"
            },
            {
                "room_code": "B201",
                "room_name": "Phòng thí nghiệm",
                "capacity": 25,
                "building": "Tòa B",
                "floor": "Tầng 2",
                "equipment": "Thiết bị thí nghiệm, Bàn thí nghiệm",
                "status": "active"
            },
            {
                "room_code": "C101",
                "room_name": "Phòng họp nhỏ",
                "capacity": 15,
                "building": "Tòa C",
                "floor": "Tầng 1",
                "equipment": "Bàn họp, TV, Điều hòa",
                "status": "active"
            },
            {
                "room_code": "C102",
                "room_name": "Phòng đa năng",
                "capacity": 60,
                "building": "Tòa C",
                "floor": "Tầng 1",
                "equipment": "Ghế xếp, Máy chiếu di động",
                "status": "active"
            },
            {
                "room_code": "D101",
                "room_name": "Phòng học ngoại ngữ",
                "capacity": 35,
                "building": "Tòa D",
                "floor": "Tầng 1",
                "equipment": "Hệ thống nghe nhìn, Tai nghe",
                "status": "active"
            },
            {
                "room_code": "A301",
                "room_name": "Phòng bảo trì",
                "capacity": 20,
                "building": "Tòa A",
                "floor": "Tầng 3",
                "equipment": "Đang sửa chữa",
                "status": "inactive"
            }
        ]
        
        rooms = []
        for room_data in rooms_data:
            room = Room(
                room_code=room_data["room_code"],
                room_name=room_data["room_name"],
                capacity=room_data["capacity"],
                building=room_data["building"],
                floor=room_data["floor"],
                equipment=room_data["equipment"],
                status=room_data["status"],
                create_by_admin=admin.account_id
            )
            db.add(room)
            rooms.append(room)
        
        db.commit()
        print(f"✅ Đã tạo {len(rooms)} phòng")
        
        # ============= TẠO ĐẶT PHÒNG =============
        print("\n📅 Tạo đặt phòng...")
        
        now = datetime.now()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        bookings_data = [
            # Booking đã được duyệt (hôm nay)
            {
                "room": rooms[0],  # A101
                "student": users[0],
                "start_time": today + timedelta(hours=8),
                "end_time": today + timedelta(hours=10),
                "note": "Học lập trình Python",
                "status": "approved",
                "approved_by": admin.account_id,
                "approval_time": now - timedelta(days=1)
            },
            {
                "room": rooms[1],  # A102
                "student": users[1],
                "start_time": today + timedelta(hours=10),
                "end_time": today + timedelta(hours=12),
                "note": "Học cấu trúc dữ liệu",
                "status": "approved",
                "approved_by": admin.account_id,
                "approval_time": now - timedelta(days=1)
            },
            # Booking đang chờ duyệt
            {
                "room": rooms[2],  # A201
                "student": users[2],
                "start_time": today + timedelta(days=1, hours=14),
                "end_time": today + timedelta(days=1, hours=16),
                "note": "Thực hành lập trình web",
                "status": "pending"
            },
            {
                "room": rooms[3],  # B101
                "student": users[3],
                "start_time": today + timedelta(days=2, hours=9),
                "end_time": today + timedelta(days=2, hours=11),
                "note": "Hội thảo khoa học",
                "status": "pending"
            },
            # Booking đã được duyệt (ngày mai)
            {
                "room": rooms[0],  # A101
                "student": users[0],
                "start_time": today + timedelta(days=1, hours=8),
                "end_time": today + timedelta(days=1, hours=10),
                "note": "Học Machine Learning",
                "status": "approved",
                "approved_by": admin.account_id,
                "approval_time": now
            },
            # Booking bị từ chối
            {
                "room": rooms[4],  # B201
                "student": users[1],
                "start_time": today + timedelta(days=3, hours=13),
                "end_time": today + timedelta(days=3, hours=15),
                "note": "Thí nghiệm hóa học",
                "status": "rejected",
                "approved_by": admin.account_id,
                "approval_time": now - timedelta(hours=2)
            },
            # Booking đã hủy
            {
                "room": rooms[5],  # C101
                "student": users[2],
                "start_time": today + timedelta(days=4, hours=15),
                "end_time": today + timedelta(days=4, hours=17),
                "note": "Họp nhóm",
                "status": "cancelled"
            },
            # Thêm booking trong tuần
            {
                "room": rooms[6],  # C102
                "student": users[3],
                "start_time": today + timedelta(days=5, hours=10),
                "end_time": today + timedelta(days=5, hours=12),
                "note": "Sự kiện sinh viên",
                "status": "pending"
            },
            {
                "room": rooms[7],  # D101
                "student": users[0],
                "start_time": today + timedelta(days=3, hours=14),
                "end_time": today + timedelta(days=3, hours=16),
                "note": "Học tiếng Anh",
                "status": "approved",
                "approved_by": admin.account_id,
                "approval_time": now
            }
        ]
        
        for booking_data in bookings_data:
            booking = RoomBooking(
                room_id=booking_data["room"].room_id,
                student_id=booking_data["student"].account_id,
                start_time=booking_data["start_time"],
                end_time=booking_data["end_time"],
                note=booking_data["note"],
                status=booking_data["status"],
                booking_date=now - timedelta(days=2),
                approved_by=booking_data.get("approved_by"),
                approval_time=booking_data.get("approval_time")
            )
            db.add(booking)
        
        db.commit()
        print(f"✅ Đã tạo {len(bookings_data)} đặt phòng")
        
        # ============= THỐNG KÊ =============
        print("\n" + "="*50)
        print("📊 THỐNG KÊ DỮ LIỆU MẪU")
        print("="*50)
        
        print(f"\n👥 Tài khoản:")
        print(f"   - Admin: 1")
        print(f"   - User: {len(users)}")
        print(f"   - Tổng: {len(users) + 1}")
        
        print(f"\n🏢 Phòng:")
        active_rooms = [r for r in rooms if r.status == "active"]
        inactive_rooms = [r for r in rooms if r.status == "inactive"]
        print(f"   - Hoạt động: {len(active_rooms)}")
        print(f"   - Không hoạt động: {len(inactive_rooms)}")
        print(f"   - Tổng: {len(rooms)}")
        
        print(f"\n📅 Đặt phòng:")
        pending = len([b for b in bookings_data if b["status"] == "pending"])
        approved = len([b for b in bookings_data if b["status"] == "approved"])
        rejected = len([b for b in bookings_data if b["status"] == "rejected"])
        cancelled = len([b for b in bookings_data if b["status"] == "cancelled"])
        print(f"   - Chờ duyệt: {pending}")
        print(f"   - Đã duyệt: {approved}")
        print(f"   - Từ chối: {rejected}")
        print(f"   - Đã hủy: {cancelled}")
        print(f"   - Tổng: {len(bookings_data)}")
        
        print("\n" + "="*50)
        print("🔑 THÔNG TIN ĐĂNG NHẬP")
        print("="*50)
        print("\n📌 Admin:")
        print("   Username: admin")
        print("   Password: admin123")
        print("\n📌 Users (tất cả đều có password: 123456):")
        for user_data in users_data:
            print(f"   - {user_data['username']} ({user_data['fullname']})")
        
        print("\n✅ Tạo dữ liệu mẫu thành công!")
        print("🚀 Chạy server: uvicorn main:app --reload")
        print("🌐 Mở trình duyệt: http://localhost:8000/static/login.html")
        
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_sample_data()
