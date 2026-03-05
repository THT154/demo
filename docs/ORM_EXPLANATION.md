# Giải thích chi tiết ORM Models

## Tổng quan

ORM (Object-Relational Mapping) là kỹ thuật ánh xạ giữa:
- **Object** (Python class) ↔ **Table** (MySQL table)
- **Attribute** (class property) ↔ **Column** (table column)
- **Instance** (object) ↔ **Row** (table row)

---

## Class Account - Chi tiết từng dòng

```python
class Account(Base):
```
**Giải thích:**
- Tạo class `Account` kế thừa từ `Base`
- `Base` là declarative base của SQLAlchemy
- Class này sẽ được map thành table trong database

---

```python
__tablename__ = "account"
```
**Giải thích:**
- Chỉ định tên table trong database là `account`
- Nếu không có dòng này, SQLAlchemy sẽ tự động đặt tên (thường là lowercase của class name)

**SQL tương đương:**
```sql
CREATE TABLE account (
    ...
);
```

---

```python
account_id = Column(Integer, primary_key=True, index=True)
```
**Giải thích từng phần:**

**`account_id`**: Tên attribute trong Python
- Truy cập: `user.account_id`

**`Column(Integer, ...)`**: Định nghĩa cột
- `Integer`: Kiểu dữ liệu INT trong MySQL
- Tương đương: `INT` trong SQL

**`primary_key=True`**: Khóa chính
- Unique và NOT NULL tự động
- Thường dùng cho ID
- Chỉ có 1 primary key trong 1 table

**`index=True`**: Tạo index
- Tăng tốc độ query
- Quan trọng cho primary key và foreign key

**SQL tương đương:**
```sql
account_id INT PRIMARY KEY AUTO_INCREMENT,
INDEX idx_account_id (account_id)
```

---

```python
username = Column(String(128), unique=True, nullable=False, index=True)
```
**Giải thích:**

**`String(128)`**: VARCHAR(128)
- Chuỗi tối đa 128 ký tự
- Trong MySQL: `VARCHAR(128)`

**`unique=True`**: Unique constraint
- Không được trùng lặp
- MySQL tự động tạo unique index
- Nếu insert trùng → IntegrityError

**`nullable=False`**: NOT NULL
- Bắt buộc phải có giá trị
- Không được để NULL
- Nếu không có → Error

**`index=True`**: Tạo index
- Tăng tốc query `WHERE username = ?`
- Quan trọng cho login (query theo username)

**SQL tương đương:**
```sql
username VARCHAR(128) NOT NULL UNIQUE,
INDEX idx_username (username)
```

**Ví dụ sử dụng:**
```python
# Tạo user
user = Account(username="admin")  # OK
user = Account(username=None)     # Error: nullable=False

# Query
user = db.query(Account).filter(
    Account.username == "admin"  # Nhanh vì có index
).first()

# Insert trùng
user1 = Account(username="admin")
user2 = Account(username="admin")  # Error: unique constraint
```

---

```python
email = Column(String(256), unique=True, nullable=True)
```
**Giải thích:**

**`String(256)`**: VARCHAR(256)
- Email có thể dài → 256 ký tự

**`unique=True`**: Không được trùng email
- Nhưng có thể NULL

**`nullable=True`**: Có thể NULL
- Email không bắt buộc
- Default của Column là `nullable=True`

**Lưu ý về unique + nullable:**
- MySQL cho phép nhiều NULL trong unique column
- NULL ≠ NULL trong SQL

**SQL tương đương:**
```sql
email VARCHAR(256) UNIQUE NULL
```

**Ví dụ:**
```python
user1 = Account(username="user1", email=None)     # OK
user2 = Account(username="user2", email=None)     # OK (nhiều NULL)
user3 = Account(username="user3", email="a@b.c")  # OK
user4 = Account(username="user4", email="a@b.c")  # Error (trùng email)
```

---

```python
password = Column(String(256), nullable=False)
```
**Giải thích:**

**`String(256)`**: VARCHAR(256)
- Bcrypt hash dài ~60 ký tự
- Dùng 256 để an toàn (có thể đổi algorithm sau)

**`nullable=False`**: Bắt buộc
- Không thể tạo user không có password

**Không có `unique=True`:**
- Nhiều user có thể có cùng password (sau khi hash)
- Bcrypt hash khác nhau mỗi lần (do salt)

**Ví dụ:**
```python
# Hash password
hashed = pwd_ctx.hash("123456")
# $2b$12$KIXxLVZ5qZ5YQ7Z5YQ7Z5u...

user = Account(
    username="admin",
    password=hashed  # Lưu hash, không lưu plain text
)
```

---

```python
role = Column(String(32), default="user")
```
**Giải thích:**

**`String(32)`**: VARCHAR(32)
- Đủ cho "admin", "user", "teacher", etc.

**`default="user"`**: Giá trị mặc định
- Nếu không chỉ định role → tự động là "user"
- Áp dụng ở Python level (không phải database level)

**SQL tương đương:**
```sql
role VARCHAR(32) DEFAULT 'user'
```

**Ví dụ:**
```python
# Không chỉ định role
user = Account(username="test", password="...")
print(user.role)  # "user"

# Chỉ định role
admin = Account(username="admin", password="...", role="admin")
print(admin.role)  # "admin"
```

---

```python
fullname = Column(String(256), nullable=True)
gender = Column(String(16), nullable=True)
date_of_birth = Column(DateTime, nullable=True)
phone = Column(String(32), nullable=True)
```
**Giải thích:**

Tất cả đều `nullable=True` → không bắt buộc

**`fullname`**: Họ tên đầy đủ
- VARCHAR(256)

**`gender`**: Giới tính
- VARCHAR(16): "Nam", "Nữ", "Khác"

**`date_of_birth`**: Ngày sinh
- `DateTime`: DATETIME trong MySQL
- Lưu cả ngày và giờ

**`phone`**: Số điện thoại
- VARCHAR(32): đủ cho format quốc tế

**Ví dụ:**
```python
from datetime import datetime

user = Account(
    username="nguyenvana",
    password=hashed,
    fullname="Nguyễn Văn A",
    gender="Nam",
    date_of_birth=datetime(2000, 1, 1),
    phone="0912345678"
)
```

---

```python
is_deleted = Column(Boolean, default=False)
```
**Giải thích:**

**`Boolean`**: TINYINT(1) trong MySQL
- True = 1
- False = 0

**`default=False`**: Mặc định chưa xóa
- Soft delete pattern
- Không xóa thật, chỉ đánh dấu

**SQL tương đương:**
```sql
is_deleted TINYINT(1) DEFAULT 0
```

**Ví dụ sử dụng:**
```python
# Xóa user (soft delete)
user.is_deleted = True
db.commit()

# Query chỉ lấy user chưa xóa
users = db.query(Account).filter(
    Account.is_deleted == False
).all()

# Khôi phục user
user.is_deleted = False
db.commit()
```

---

```python
created_at = Column(DateTime, default=datetime.utcnow)
```
**Giải thích:**

**`DateTime`**: DATETIME trong MySQL
- Lưu ngày giờ

**`default=datetime.utcnow`**: Tự động set thời gian tạo
- `datetime.utcnow` là function (không có `()`)
- SQLAlchemy sẽ gọi function khi tạo record
- Dùng UTC để tránh timezone issues

**Lưu ý:**
```python
# ĐÚNG
default=datetime.utcnow  # Function reference

# SAI
default=datetime.utcnow()  # Gọi ngay lập tức → cố định
```

**SQL tương đương:**
```sql
created_at DATETIME DEFAULT CURRENT_TIMESTAMP
```

**Ví dụ:**
```python
user = Account(username="test", password="...")
db.add(user)
db.commit()

print(user.created_at)  # 2026-03-05 15:30:00
```

---

```python
bookings = relationship("RoomBooking", back_populates="account", 
                       foreign_keys="RoomBooking.student_id")
```
**Giải thích chi tiết:**

**`relationship(...)`**: Định nghĩa quan hệ
- KHÔNG tạo column trong database
- Chỉ là helper để query

**`"RoomBooking"`**: Class liên quan
- String vì RoomBooking chưa được define
- Có thể dùng class trực tiếp nếu đã define

**`back_populates="account"`**: Quan hệ 2 chiều
- Trong RoomBooking có `account = relationship(..., back_populates="bookings")`
- Tạo link 2 chiều

**`foreign_keys="RoomBooking.student_id"`**: Chỉ định foreign key
- Vì RoomBooking có nhiều FK đến Account (student_id, teacher_id)
- Phải chỉ rõ dùng FK nào

**Ví dụ sử dụng:**
```python
# Lấy user
user = db.query(Account).filter(Account.username == "admin").first()

# Lấy tất cả bookings của user (không cần query thêm)
bookings = user.bookings
# SQLAlchemy tự động JOIN

# SQL tương đương:
# SELECT * FROM room_booking 
# WHERE student_id = user.account_id
```

**Không có relationship:**
```python
# Phải query thủ công
bookings = db.query(RoomBooking).filter(
    RoomBooking.student_id == user.account_id
).all()
```

**Có relationship:**
```python
# Đơn giản hơn
bookings = user.bookings
```

---

## Class Room - Chi tiết

```python
class Room(Base):
    __tablename__ = "room"
```
Tương tự Account, map thành table `room`

---

```python
room_id = Column(Integer, primary_key=True, index=True)
```
Primary key, tự động tăng

---

```python
room_code = Column(String(64), unique=True, nullable=False)
```
**Giải thích:**
- Mã phòng: "A101", "B202"
- Unique: không được trùng
- NOT NULL: bắt buộc

**Ví dụ:**
```python
room1 = Room(room_code="A101", room_name="Phòng 101")
room2 = Room(room_code="A101", room_name="Phòng khác")  # Error: unique
```

---

```python
room_name = Column(String(256), nullable=False)
capacity = Column(Integer, default=0)
building = Column(String(128), nullable=True)
floor = Column(String(64), nullable=True)
equipment = Column(Text, nullable=True)
```
**Giải thích:**

**`room_name`**: Tên phòng (bắt buộc)

**`capacity`**: Sức chứa
- Integer: số người
- Default 0

**`building`**: Tòa nhà (không bắt buộc)

**`floor`**: Tầng (không bắt buộc)

**`equipment`**: Thiết bị
- `Text`: TEXT trong MySQL (không giới hạn độ dài)
- Có thể lưu JSON string

**Ví dụ:**
```python
room = Room(
    room_code="A101",
    room_name="Phòng học lý thuyết 1",
    capacity=50,
    building="Tòa A",
    floor="Tầng 1",
    equipment="Máy chiếu, Bảng thông minh, Điều hòa"
)
```

---

```python
create_by_admin = Column(Integer, nullable=True)
```
**Giải thích:**
- Lưu ID của admin tạo phòng
- Không có foreign key constraint (nullable)
- Có thể dùng để audit

**Ví dụ:**
```python
room = Room(
    room_code="A101",
    room_name="Phòng 101",
    create_by_admin=admin.account_id  # Lưu ID admin
)
```

---

```python
status = Column(String(32), default="active")
```
**Giải thích:**
- "active": Phòng đang hoạt động
- "inactive": Phòng đang bảo trì
- Default: "active"

**Ví dụ:**
```python
# Query chỉ phòng active
rooms = db.query(Room).filter(
    Room.status == "active",
    Room.is_deleted == False
).all()
```

---

```python
is_deleted = Column(Boolean, default=False)
```
Soft delete, tương tự Account

---

```python
bookings = relationship("RoomBooking", back_populates="room")
```
**Giải thích:**
- Quan hệ 1-nhiều: 1 Room có nhiều Bookings
- `back_populates="room"`: Link với RoomBooking.room

**Ví dụ:**
```python
# Lấy phòng
room = db.query(Room).filter(Room.room_code == "A101").first()

# Lấy tất cả bookings của phòng
bookings = room.bookings

# Kiểm tra phòng có booking nào không
if room.bookings:
    print("Phòng đã có booking")
```

---

## So sánh với SQL thuần

### Tạo table bằng SQL:
```sql
CREATE TABLE account (
    account_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(128) NOT NULL UNIQUE,
    email VARCHAR(256) UNIQUE,
    password VARCHAR(256) NOT NULL,
    role VARCHAR(32) DEFAULT 'user',
    fullname VARCHAR(256),
    gender VARCHAR(16),
    date_of_birth DATETIME,
    phone VARCHAR(32),
    is_deleted TINYINT(1) DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_username (username)
);
```

### Tạo table bằng ORM:
```python
class Account(Base):
    __tablename__ = "account"
    account_id = Column(Integer, primary_key=True, index=True)
    username = Column(String(128), unique=True, nullable=False, index=True)
    # ...

# Tạo table
Base.metadata.create_all(bind=engine)
```

---

## Lợi ích của ORM

### 1. Type Safety
```python
# ORM - IDE autocomplete
user.username  # IDE biết đây là string
user.account_id  # IDE biết đây là int

# SQL - Không có type safety
row['username']  # Có thể là gì cũng được
```

### 2. Relationship
```python
# ORM - Tự động JOIN
user.bookings  # Lấy tất cả bookings

# SQL - Phải JOIN thủ công
SELECT * FROM room_booking 
WHERE student_id = ?
```

### 3. Query Builder
```python
# ORM - Dễ đọc
users = db.query(Account).filter(
    Account.username.like("%admin%"),
    Account.is_deleted == False
).order_by(Account.created_at.desc()).limit(10).all()

# SQL - Dễ sai
query = f"SELECT * FROM account WHERE username LIKE '%{search}%'"
# SQL injection risk!
```

### 4. Database Agnostic
```python
# Cùng 1 code ORM
# Chỉ đổi connection string
# MySQL → PostgreSQL → SQLite
```

---

## Tổng kết

### Column types thường dùng:
- `Integer`: INT
- `String(n)`: VARCHAR(n)
- `Text`: TEXT (unlimited)
- `Boolean`: TINYINT(1)
- `DateTime`: DATETIME
- `Float`: FLOAT
- `Numeric`: DECIMAL

### Column options:
- `primary_key=True`: Khóa chính
- `unique=True`: Không trùng lặp
- `nullable=False`: Bắt buộc (NOT NULL)
- `index=True`: Tạo index
- `default=value`: Giá trị mặc định

### Relationship:
- `relationship()`: Định nghĩa quan hệ
- `back_populates`: Link 2 chiều
- `foreign_keys`: Chỉ định FK

---

**Câu hỏi thường gặp:**

**Q: Tại sao dùng `datetime.utcnow` không có `()`?**
A: Vì SQLAlchemy cần function reference, sẽ gọi khi tạo record. Nếu có `()` thì gọi ngay lập tức → thời gian cố định.

**Q: Relationship có tạo column không?**
A: KHÔNG. Relationship chỉ là helper để query, không tạo column trong database.

**Q: Unique + Nullable hoạt động thế nào?**
A: MySQL cho phép nhiều NULL trong unique column. NULL ≠ NULL.

**Q: Tại sao cần index?**
A: Tăng tốc độ query. Đặc biệt quan trọng cho primary key, foreign key, và columns thường dùng trong WHERE.
