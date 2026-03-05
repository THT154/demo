# Room Booking System

Hệ thống đặt phòng với FastAPI backend, MySQL database và giao diện web đơn giản.

## Yêu cầu hệ thống

- Python 3.8+
- MySQL Server 5.7+ hoặc MariaDB 10.3+

## Cài đặt nhanh

```bash
# Clone hoặc tải project về
cd room-booking-system

# Chạy script setup tự động
python setup.py
```

Script sẽ hướng dẫn bạn:
1. Tạo file .env
2. Cài đặt dependencies
3. Tạo MySQL database
4. Tạo dữ liệu mẫu
5. Kiểm tra kết nối

## Cài đặt thủ công

### Yêu cầu hệ thống:
- Python 3.8+
- MySQL Server 5.7+ hoặc MariaDB 10.3+

### Bước 1: Cài đặt thư viện

```bash
pip install -r requirements.txt
```

### Bước 2: Cấu hình MySQL

1. Đảm bảo MySQL Server đang chạy

2. Sao chép file cấu hình mẫu:
```bash
cp .env.example .env
```

3. Cập nhật file `.env` với thông tin MySQL của bạn:
```env
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/room_booking
SECRET_KEY=your-secret-key
```

Thay đổi:
- `root` → username MySQL của bạn
- `password` → password MySQL của bạn
- `localhost:3306` → host và port MySQL (mặc định là localhost:3306)
- `room_booking` → tên database (có thể giữ nguyên)

### Bước 3: Tạo Database MySQL

```bash
python create_mysql_db.py
```

Script này sẽ tạo database `room_booking` trong MySQL.

### Bước 4: Tạo dữ liệu mẫu

**Cách 1: Database đầy đủ (khuyến nghị)**
```bash
python create_sample_data.py
```
Script này sẽ tạo:
- 1 admin + 4 users
- 9 phòng (8 active, 1 inactive)
- 9 bookings với các trạng thái khác nhau

**Cách 2: Database cơ bản**
```bash
python init_db.py
```
Script này chỉ tạo:
- 1 admin
- 3 phòng cơ bản

### Bước 5: Kiểm tra kết nối

```bash
python check_db.py
```

### Bước 6: Chạy server

```bash
python -m uvicorn main:app --reload
```

Server sẽ chạy tại: `http://localhost:8000`

## Sử dụng

### Giao diện Web
1. Mở trình duyệt
2. Truy cập: `http://localhost:8000/static/login.html`
3. Đăng nhập với tài khoản admin hoặc đăng ký tài khoản mới
4. Xem danh sách phòng và tạo booking

### API Documentation
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Test kết nối
- Test page: `http://localhost:8000/static/test.html`

## Tài khoản mặc định

**Admin:**
- Username: `admin`
- Password: `admin123`

**Users (nếu dùng create_sample_data.py):**
- Username: `nguyenvana`, `tranthib`, `levanc`, `phamthid`
- Password: `123456` (cho tất cả users)

## API Endpoints

- `POST /register` - Đăng ký tài khoản mới
- `POST /login` - Đăng nhập
- `GET /rooms` - Lấy danh sách phòng
- `POST /bookings` - Tạo đặt phòng (yêu cầu đăng nhập)
- `POST /approve` - Duyệt/từ chối đặt phòng (chỉ admin)

## Cấu trúc thư mục

```
.
├── main.py                  # FastAPI backend
├── requirements.txt         # Python dependencies
├── .env                     # Cấu hình MySQL (không commit)
├── .env.example             # Mẫu cấu hình
├── .gitignore               # Git ignore file
├── README.md                # Hướng dẫn sử dụng
├── TROUBLESHOOTING.md       # Hướng dẫn khắc phục lỗi
├── create_mysql_db.py       # Script tạo MySQL database
├── create_sample_data.py    # Script tạo dữ liệu đầy đủ
├── init_db.py               # Script tạo dữ liệu cơ bản
├── check_db.py              # Script kiểm tra kết nối database
└── static/                  # Frontend files
    ├── index.html           # Trang chủ (redirect)
    ├── login.html           # Trang đăng nhập
    ├── login.js
    ├── register.html        # Trang đăng ký
    ├── register.js
    ├── rooms.html           # Trang danh sách phòng
    ├── rooms.js
    ├── rooms.css
    ├── style.css            # CSS chung
    └── test.html            # Trang test API
```

## Cấu hình MySQL

### Thông tin kết nối
```env
DATABASE_URL=mysql+pymysql://username:password@host:port/database
```

### Ví dụ:
```env
# Local MySQL
DATABASE_URL=mysql+pymysql://root:123456@localhost:3306/room_booking

# Remote MySQL
DATABASE_URL=mysql+pymysql://user:pass@192.168.1.100:3306/room_booking

# MySQL với port khác
DATABASE_URL=mysql+pymysql://root:@localhost:3307/room_booking
```

### Tính năng MySQL:
- Connection pooling (10 connections, max 20)
- Auto reconnect khi mất kết nối
- Pool recycle sau 1 giờ
- UTF-8 encoding
- Hỗ trợ concurrent users tốt
