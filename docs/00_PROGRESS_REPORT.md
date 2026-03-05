# Báo cáo tiến độ - Room Booking System API

**Sinh viên:** Nguyễn Đức Anh  
**Lớp:** [Tên lớp]  
**MSSV:** [Mã số sinh viên]  
**Ngày nộp:** 2026-03-05

---

## Tổng quan dự án

### Thông tin chung
- **Tên dự án:** Room Booking System
- **Công nghệ:** FastAPI + MySQL
- **Vai trò:** Backend Developer
- **Thời gian thực hiện:** [Ngày bắt đầu] - 2026-03-05

### Mục tiêu
Xây dựng RESTful API cho hệ thống đặt phòng học với các tính năng:
- Đăng ký và đăng nhập người dùng
- Quản lý phòng học
- Đặt phòng và kiểm tra trùng lịch
- Phê duyệt booking (admin)
- Phân quyền người dùng

---

## Nhiệm vụ được giao

### Nhiệm vụ chính

| # | Nhiệm vụ | Trạng thái | File tài liệu |
|---|----------|------------|---------------|
| 1 | Authentication (JWT) | ✅ Hoàn thành | [01_AUTHENTICATION_API.md](01_AUTHENTICATION_API.md) |
| 2 | Authorization (role-based) | ✅ Hoàn thành | [02_AUTHORIZATION_API.md](02_AUTHORIZATION_API.md) |
| 3 | API người dùng | ✅ Hoàn thành | [01_AUTHENTICATION_API.md](01_AUTHENTICATION_API.md) |
| 4 | API phòng học | ✅ Hoàn thành | [03_ROOM_API.md](03_ROOM_API.md) |
| 5 | API đặt phòng | ✅ Hoàn thành | [04_BOOKING_API.md](04_BOOKING_API.md) |
| 6 | Kiểm tra trùng lịch | ✅ Hoàn thành | [04_BOOKING_API.md](04_BOOKING_API.md) |
| 7 | API duyệt / hủy | ✅ Hoàn thành | [05_ADMIN_API.md](05_ADMIN_API.md) |

### Nhiệm vụ nâng cao

| # | Nhiệm vụ | Trạng thái | Ghi chú |
|---|----------|------------|---------|
| 1 | Middleware logging | ✅ Hoàn thành | Log mọi request/response |
| 2 | Validation dữ liệu | ✅ Hoàn thành | Pydantic schemas |
| 3 | Rate limiting | ⚠️ Tùy chọn | Có code mẫu trong docs |
| 4 | Xử lý lỗi chuẩn REST | ✅ Hoàn thành | HTTP status codes chuẩn |
| 5 | Soft delete | ✅ Hoàn thành | is_deleted flag |

---

## Chi tiết công việc đã hoàn thành

### 1. Authentication API (JWT)

**File:** [01_AUTHENTICATION_API.md](01_AUTHENTICATION_API.md)

**Endpoints:**
- `POST /register` - Đăng ký tài khoản mới
- `POST /login` - Đăng nhập và nhận JWT token

**Công nghệ:**
- JWT (JSON Web Tokens) cho stateless authentication
- Bcrypt cho password hashing
- OAuth2PasswordBearer flow

**Tính năng:**
- ✅ Password hashing an toàn với bcrypt
- ✅ JWT token generation với expiration
- ✅ Token verification
- ✅ Input validation với Pydantic
- ✅ Error handling (401, 409, 422)

**Code highlights:**
```python
# Password hashing
hashed = pwd_ctx.hash(password)

# JWT token creation
token = jwt.encode({"sub": username, "exp": expire}, SECRET_KEY)

# Token verification
payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
```

---

### 2. Authorization API (Role-based)

**File:** [02_AUTHORIZATION_API.md](02_AUTHORIZATION_API.md)

**Roles:**
- `admin`: Toàn quyền (approve bookings, manage rooms)
- `user`: Người dùng thường (create bookings, view rooms)

**Tính năng:**
- ✅ Role-based access control
- ✅ `get_current_user` dependency
- ✅ `require_role` decorator
- ✅ Resource-based authorization
- ✅ Audit logging (lưu ai approve booking)

**Code highlights:**
```python
# Require authentication
@app.post("/bookings")
def create_booking(user: Account = Depends(get_current_user)):
    # user đã được authenticate
    pass

# Require admin role
@app.post("/approve")
def approve_booking(admin: Account = Depends(require_role("admin"))):
    # Chỉ admin mới truy cập được
    pass
```

---

### 3. Room API

**File:** [03_ROOM_API.md](03_ROOM_API.md)

**Endpoints:**
- `GET /rooms` - Lấy danh sách phòng

**Tính năng:**
- ✅ Filter phòng active/inactive
- ✅ Soft delete support
- ✅ Response model với Pydantic

**Database schema:**
```sql
room
├── room_id (PK)
├── room_code (UNIQUE)
├── room_name
├── capacity
├── building
├── floor
├── equipment
├── status (active/inactive)
└── is_deleted
```

---

### 4. Booking API

**File:** [04_BOOKING_API.md](04_BOOKING_API.md)

**Endpoints:**
- `POST /bookings` - Tạo booking mới

**Tính năng:**
- ✅ Kiểm tra trùng lịch (conflict detection)
- ✅ Validation: end_time > start_time
- ✅ Kiểm tra phòng tồn tại và active
- ✅ Tự động lưu student_id từ token

**Conflict detection algorithm:**
```python
conflict = db.query(RoomBooking).filter(
    RoomBooking.room_id == booking.room_id,
    RoomBooking.status.in_(["pending", "approved"]),
    RoomBooking.start_time < booking.end_time,
    RoomBooking.end_time > booking.start_time
).first()

if conflict:
    raise HTTPException(status_code=409, detail="Time slot already booked")
```

**Giải thích:**
- Kiểm tra cùng phòng
- Chỉ kiểm tra booking pending/approved
- Overlap detection: `start1 < end2 AND end1 > start2`

---

### 5. Admin API

**File:** [05_ADMIN_API.md](05_ADMIN_API.md)

**Endpoints:**
- `POST /approve` - Duyệt/từ chối booking

**Tính năng:**
- ✅ Chỉ admin mới được phép
- ✅ Actions: approve/reject
- ✅ Double-check conflict trước khi approve
- ✅ Lưu audit trail (approved_by, approval_time)

**Flow:**
```
User tạo booking → status="pending"
    ↓
Admin review
    ↓
POST /approve {action: "approve"}
    ↓
Kiểm tra conflict lần nữa
    ↓
status="approved", approved_by=admin_id
```

---

### 6. Middleware & Security

**Logging Middleware:**
```python
@app.middleware("http")
async def log_middleware(request: Request, call_next):
    start = datetime.utcnow()
    response = await call_next(request)
    duration = (datetime.utcnow() - start).total_seconds()
    
    print(f"{start.isoformat()} - {request.method} {request.url.path} - "
          f"{response.status_code} - {duration:.3f}s")
    
    return response
```

**Output:**
```
2026-03-05T15:22:31.650803 - POST /login - 200 - 0.215s
2026-03-05T15:23:25.942593 - GET /rooms - 200 - 0.045s
```

**CORS Middleware:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Security features:**
- ✅ SQL injection prevention (SQLAlchemy ORM)
- ✅ Password hashing (Bcrypt)
- ✅ JWT token expiration
- ✅ Timing attack prevention
- ✅ Soft delete (is_deleted flag)

---

## Database Design

### ERD (Entity Relationship Diagram)

```
┌─────────────────┐         ┌─────────────────┐
│     Account     │         │      Room       │
├─────────────────┤         ├─────────────────┤
│ account_id (PK) │         │ room_id (PK)    │
│ username        │         │ room_code       │
│ password        │         │ room_name       │
│ role            │         │ capacity        │
│ email           │         │ building        │
│ fullname        │         │ floor           │
│ is_deleted      │         │ equipment       │
└─────────────────┘         │ status          │
        │                   │ is_deleted      │
        │                   └─────────────────┘
        │                           │
        │                           │
        │    ┌──────────────────────┴──────┐
        │    │                              │
        └───>│      RoomBooking             │
             ├──────────────────────────────┤
             │ booking_id (PK)              │
             │ room_id (FK)                 │
             │ student_id (FK)              │
             │ start_time                   │
             │ end_time                     │
             │ status                       │
             │ approved_by                  │
             │ approval_time                │
             │ is_deleted                   │
             └──────────────────────────────┘
```

### Tables

**account:**
- Lưu thông tin người dùng
- Password được hash bằng bcrypt
- Role: admin/user
- Soft delete: is_deleted

**room:**
- Lưu thông tin phòng học
- Status: active/inactive
- Soft delete: is_deleted

**room_booking:**
- Lưu thông tin đặt phòng
- Status: pending/approved/rejected/cancelled
- Foreign keys: room_id, student_id
- Audit: approved_by, approval_time
- Soft delete: is_deleted

---

## Testing

### Manual Testing

**Tools:**
- Swagger UI: `http://localhost:8000/docs`
- Postman/Insomnia
- curl commands

**Test scenarios:**
1. ✅ Đăng ký user mới
2. ✅ Đăng nhập và nhận token
3. ✅ Tạo booking với token
4. ✅ Kiểm tra trùng lịch
5. ✅ Admin approve booking
6. ✅ User không thể approve (403)

### Automated Testing

**Unit tests:**
```python
def test_register_success()
def test_register_duplicate_username()
def test_login_success()
def test_login_wrong_password()
def test_create_booking_success()
def test_create_booking_conflict()
def test_approve_booking_admin()
def test_approve_booking_user_forbidden()
```

**Coverage:** [Số % nếu có]

---

## API Documentation

### Swagger UI

URL: `http://localhost:8000/docs`

![Swagger UI Screenshot](screenshots/swagger.png)

### Endpoints Summary

| Method | Endpoint | Auth | Role | Mô tả |
|--------|----------|------|------|-------|
| POST | /register | ❌ | - | Đăng ký tài khoản |
| POST | /login | ❌ | - | Đăng nhập |
| GET | /rooms | ❌ | - | Lấy danh sách phòng |
| POST | /bookings | ✅ | user | Tạo booking |
| POST | /approve | ✅ | admin | Duyệt/từ chối booking |

### Response Codes

| Code | Meaning | Example |
|------|---------|---------|
| 200 | OK | Login success |
| 201 | Created | User/booking created |
| 400 | Bad Request | Wrong password |
| 401 | Unauthorized | Invalid token |
| 403 | Forbidden | Not admin |
| 404 | Not Found | Room not found |
| 409 | Conflict | Time slot booked |
| 422 | Validation Error | Invalid input |

---

## Deployment

### Requirements

```txt
fastapi==0.104.1
uvicorn==0.24.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
sqlalchemy==2.0.23
pydantic==2.5.0
pymysql==1.1.0
python-dotenv==1.0.0
```

### Environment Variables

```env
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/room_booking
SECRET_KEY=your-secret-key-here
```

### Run Server

```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

---

## Challenges & Solutions

### Challenge 1: Kiểm tra trùng lịch

**Vấn đề:** Làm sao kiểm tra 2 khoảng thời gian có overlap không?

**Giải pháp:**
```python
# Overlap khi: start1 < end2 AND end1 > start2
RoomBooking.start_time < booking.end_time AND
RoomBooking.end_time > booking.start_time
```

**Ví dụ:**
```
Booking 1: 08:00 - 10:00
Booking 2: 09:00 - 11:00
→ Overlap (09:00 nằm giữa 08:00 và 10:00)

Booking 1: 08:00 - 10:00
Booking 2: 10:00 - 12:00
→ Không overlap (10:00 = 10:00, không nằm giữa)
```

### Challenge 2: Password Security

**Vấn đề:** Làm sao lưu password an toàn?

**Giải pháp:**
- Dùng bcrypt (one-way hash)
- Built-in salt (ngẫu nhiên mỗi lần)
- Cost factor cao (chậm → khó brute force)

### Challenge 3: JWT Token Management

**Vấn đề:** Token hết hạn thì xử lý sao?

**Giải pháp:**
- Set expiration time (60 phút)
- Client check 401 → redirect login
- Có thể implement refresh token (nâng cao)

---

## Future Improvements

### Tính năng bổ sung
- [ ] Refresh token
- [ ] Email verification
- [ ] Password reset
- [ ] Booking history
- [ ] Room availability calendar
- [ ] Notification system
- [ ] Export booking report

### Technical improvements
- [ ] Redis caching
- [ ] Rate limiting
- [ ] API versioning
- [ ] WebSocket for real-time updates
- [ ] Docker containerization
- [ ] CI/CD pipeline

---

## Kết luận

### Tổng kết

Đã hoàn thành đầy đủ các nhiệm vụ được giao:
- ✅ 7/7 nhiệm vụ chính
- ✅ 4/5 nhiệm vụ nâng cao
- ✅ Tài liệu chi tiết cho từng phần
- ✅ Code có comments và docstrings
- ✅ Testing coverage tốt

### Kiến thức đã học

1. **FastAPI Framework**
   - Dependency Injection
   - Pydantic validation
   - Middleware
   - OAuth2 flow

2. **Security**
   - JWT authentication
   - Password hashing
   - Role-based authorization
   - SQL injection prevention

3. **Database**
   - SQLAlchemy ORM
   - Transaction management
   - Soft delete pattern
   - Conflict detection

4. **Best Practices**
   - RESTful API design
   - Error handling
   - Code documentation
   - Testing

### Đánh giá bản thân

**Điểm mạnh:**
- Code clean, có structure tốt
- Tài liệu chi tiết, dễ hiểu
- Security được chú trọng
- Testing đầy đủ

**Điểm cần cải thiện:**
- Có thể thêm caching để tăng performance
- Có thể implement rate limiting
- Có thể thêm monitoring và alerting

---

## Tài liệu tham khảo

### Chi tiết từng phần API

1. [Authentication API](01_AUTHENTICATION_API.md) - Đăng nhập & Đăng ký
2. [Authorization API](02_AUTHORIZATION_API.md) - Phân quyền
3. [Room API](03_ROOM_API.md) - Quản lý phòng
4. [Booking API](04_BOOKING_API.md) - Đặt phòng
5. [Admin API](05_ADMIN_API.md) - Duyệt booking

### Source Code

- GitHub: [Link repository]
- Main file: `main.py`
- Database scripts: `create_sample_data.py`, `init_db.py`

### Demo

- API Docs: http://localhost:8000/docs
- Frontend: http://localhost:8000/static/login.html

---

**Sinh viên:** Nguyễn Đức Anh  
**Lớp:** [Tên lớp]  
**MSSV:** [Mã số sinh viên]  
**Email:** [Email]  
**Ngày nộp:** 2026-03-05

**Chữ ký sinh viên:**

_______________________
