# Hướng dẫn cài đặt MySQL trên Windows

## Lỗi: "Can't connect to MySQL server on 'localhost'"

Lỗi này xảy ra vì MySQL Server chưa được cài đặt hoặc chưa chạy trên máy bạn.

---

## Cách 1: Cài đặt MySQL Server (Khuyến nghị)

### Bước 1: Tải MySQL

1. Truy cập: https://dev.mysql.com/downloads/installer/
2. Tải **MySQL Installer for Windows** (khoảng 400MB)
3. Chọn phiên bản "mysql-installer-community"

### Bước 2: Cài đặt

1. Chạy file installer vừa tải
2. Chọn **"Developer Default"** hoặc **"Server only"**
3. Click **"Next"** và **"Execute"** để tải các components
4. Trong phần **"Type and Networking"**:
   - Port: `3306` (mặc định)
   - Click **"Next"**

5. Trong phần **"Authentication Method"**:
   - Chọn **"Use Strong Password Encryption"**
   - Click **"Next"**

6. Trong phần **"Accounts and Roles"**:
   - Đặt **Root Password** (ví dụ: `123456`)
   - Nhớ password này để cấu hình sau
   - Click **"Next"**

7. Trong phần **"Windows Service"**:
   - Đảm bảo **"Start the MySQL Server at System Startup"** được chọn
   - Click **"Next"**

8. Click **"Execute"** để hoàn tất cài đặt

### Bước 3: Kiểm tra MySQL đang chạy

**Cách 1: Services**
1. Nhấn `Win + R`, gõ `services.msc`
2. Tìm **"MySQL80"** hoặc **"MySQL"**
3. Đảm bảo Status là **"Running"**
4. Nếu chưa chạy, click chuột phải → **"Start"**

**Cách 2: Command Line**
```cmd
mysql -u root -p
```
Nhập password đã đặt. Nếu vào được MySQL shell là thành công.

### Bước 4: Cấu hình .env

Cập nhật file `.env` với password bạn đã đặt:

```env
DATABASE_URL=mysql+pymysql://root:123456@localhost:3306/room_booking
```

Thay `123456` bằng password của bạn.

### Bước 5: Tạo database

```bash
python create_mysql_db.py
```

---

## Cách 2: Sử dụng XAMPP (Đơn giản hơn)

### Bước 1: Tải XAMPP

1. Truy cập: https://www.apachefriends.org/
2. Tải phiên bản Windows
3. Cài đặt XAMPP (chọn MySQL trong quá trình cài)

### Bước 2: Khởi động MySQL

1. Mở **XAMPP Control Panel**
2. Click **"Start"** ở dòng MySQL
3. Đợi đến khi Status hiển thị màu xanh

### Bước 3: Cấu hình .env

XAMPP mặc định không có password cho root:

```env
DATABASE_URL=mysql+pymysql://root:@localhost:3306/room_booking
```

(Để trống password sau dấu `:`)

### Bước 4: Tạo database

```bash
python create_mysql_db.py
```

---

## Cách 3: Sử dụng Docker (Cho developer)

### Bước 1: Cài Docker Desktop

1. Tải từ: https://www.docker.com/products/docker-desktop
2. Cài đặt và khởi động Docker Desktop

### Bước 2: Chạy MySQL container

```bash
docker run --name mysql-room-booking \
  -e MYSQL_ROOT_PASSWORD=123456 \
  -e MYSQL_DATABASE=room_booking \
  -p 3306:3306 \
  -d mysql:8.0
```

### Bước 3: Cấu hình .env

```env
DATABASE_URL=mysql+pymysql://root:123456@localhost:3306/room_booking
```

### Bước 4: Kiểm tra

```bash
docker ps
```

Bạn sẽ thấy container `mysql-room-booking` đang chạy.

---

## Kiểm tra kết nối

Sau khi cài đặt MySQL, chạy:

```bash
python check_db.py
```

Nếu thành công, bạn sẽ thấy:

```
[OK] Ket noi MySQL thanh cong!
   Version: 8.0.x
   Database: room_booking
```

---

## Troubleshooting

### Lỗi: Port 3306 đã được sử dụng

**Giải pháp 1:** Tìm và tắt process đang dùng port 3306
```cmd
netstat -ano | findstr :3306
taskkill /PID <PID> /F
```

**Giải pháp 2:** Đổi port MySQL
1. Mở MySQL Workbench hoặc phpMyAdmin
2. Đổi port thành 3307
3. Cập nhật .env:
```env
DATABASE_URL=mysql+pymysql://root:password@localhost:3307/room_booking
```

### Lỗi: Access denied for user 'root'@'localhost'

Password sai. Thử:

1. Reset password MySQL:
```cmd
mysql -u root
ALTER USER 'root'@'localhost' IDENTIFIED BY 'new_password';
FLUSH PRIVILEGES;
```

2. Cập nhật .env với password mới

### MySQL không start được

1. Kiểm tra log: `C:\ProgramData\MySQL\MySQL Server 8.0\Data\*.err`
2. Thử uninstall và cài lại MySQL
3. Hoặc dùng XAMPP thay thế

---

## Khuyến nghị

**Cho người mới:**
- Dùng XAMPP (đơn giản, không cần config nhiều)

**Cho developer:**
- Dùng MySQL Server chính thức (production-ready)
- Hoặc Docker (dễ quản lý, không ảnh hưởng hệ thống)

**Cho production:**
- MySQL Server chính thức
- Hoặc cloud database (AWS RDS, Google Cloud SQL)

---

## Sau khi MySQL chạy thành công

```bash
# 1. Tạo database
python create_mysql_db.py

# 2. Tạo dữ liệu mẫu
python create_sample_data.py

# 3. Kiểm tra
python check_db.py

# 4. Chạy server
python -m uvicorn main:app --reload

# 5. Mở browser
http://localhost:8000/static/login.html
```

---

## Liên hệ hỗ trợ

Nếu vẫn gặp vấn đề, cung cấp thông tin:
1. Phiên bản Windows
2. Cách cài MySQL (MySQL Server/XAMPP/Docker)
3. Nội dung file .env
4. Error message đầy đủ
