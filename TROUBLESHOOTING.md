# Hướng dẫn khắc phục lỗi

## Lỗi "Lỗi kết nối đến server" khi đăng nhập

### Nguyên nhân phổ biến:

1. **Server chưa chạy**
2. **Mở file HTML trực tiếp thay vì qua server**
3. **Port 8000 đã được sử dụng**
4. **CORS chưa được cấu hình đúng**

### Cách khắc phục:

#### Bước 1: Đảm bảo server đang chạy

```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Bạn sẽ thấy:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

#### Bước 2: Mở đúng URL

❌ **SAI** - Mở file trực tiếp:
```
file:///E:/Năm%203/a/static/login.html
```

✅ **ĐÚNG** - Mở qua server:
```
http://localhost:8000/static/login.html
```

#### Bước 3: Test kết nối

Mở trình duyệt và truy cập:
```
http://localhost:8000/static/test.html
```

Nhấn các nút test để kiểm tra:
- Test 1: Root Endpoint
- Test 2: Login API
- Test 3: Get Rooms

#### Bước 4: Kiểm tra Console

Mở Developer Tools (F12) trong trình duyệt:
- Tab Console: Xem lỗi JavaScript
- Tab Network: Xem request/response

### Lỗi thường gặp:

#### 1. CORS Error
```
Access to fetch at 'http://localhost:8000/login' from origin 'file://' has been blocked by CORS policy
```

**Giải pháp:** Mở qua http://localhost:8000/static/login.html thay vì mở file trực tiếp

#### 2. Connection Refused
```
Failed to fetch
```

**Giải pháp:** 
- Kiểm tra server có đang chạy không
- Kiểm tra port 8000 có bị chiếm không

```bash
# Windows
netstat -ano | findstr :8000

# Nếu port bị chiếm, đổi port khác
python -m uvicorn main:app --reload --port 8001
```

#### 3. 404 Not Found
```
GET http://localhost:8000/static/login.html 404 (Not Found)
```

**Giải pháp:**
- Kiểm tra thư mục static có tồn tại không
- Kiểm tra file login.html có trong thư mục static không

#### 4. MySQL Connection Error
```
sqlalchemy.exc.OperationalError: (pymysql.err.OperationalError) (2003, "Can't connect to MySQL server")
```

**Giải pháp:**
```bash
# 1. Kiểm tra MySQL đang chạy
# Windows: services.msc → tìm MySQL
# Linux: sudo systemctl status mysql

# 2. Kiểm tra cấu hình .env
cat .env

# 3. Kiểm tra kết nối
python check_db.py

# 4. Tạo database nếu chưa có
python create_mysql_db.py

# 5. Tạo dữ liệu
python create_sample_data.py
```

### Checklist đầy đủ:

- [ ] Server đang chạy (python -m uvicorn main:app --reload)
- [ ] Mở URL đúng (http://localhost:8000/static/login.html)
- [ ] Database đã được tạo (python create_sample_data.py)
- [ ] Có tài khoản admin (username: admin, password: admin123)
- [ ] Port 8000 không bị chiếm
- [ ] Không có lỗi trong console (F12)

### Test nhanh:

```bash
# 1. Kiểm tra server
curl http://localhost:8000/

# 2. Test login
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"

# 3. Test rooms
curl http://localhost:8000/rooms
```

### Liên hệ hỗ trợ:

Nếu vẫn gặp lỗi, cung cấp thông tin:
1. Thông báo lỗi đầy đủ từ Console (F12)
2. Log từ server terminal
3. URL bạn đang truy cập
4. Hệ điều hành và trình duyệt
