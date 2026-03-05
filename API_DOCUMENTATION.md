# Room Booking System - API Documentation

**Tác giả:** Nguyễn Đức Anh  
**Vai trò:** Backend Developer  
**Ngày:** 2026-03-05

---

## Mục lục

1. [Tổng quan](#tổng-quan)
2. [Authentication & Authorization](#authentication--authorization)
3. [API Endpoints](#api-endpoints)
4. [Middleware & Security](#middleware--security)
5. [Error Handling](#error-handling)
6. [Code Examples](#code-examples)

---

## Tổng quan

### Công nghệ sử dụng

- **Framework:** FastAPI 0.104.1
- **Database:** MySQL 5.7+ với SQLAlchemy ORM
- **Authentication:** JWT (JSON Web Tokens)
- **Password Hashing:** Bcrypt
- **Validation:** Pydantic V2

### Kiến trúc

```
┌─────────────┐      ┌──────────────┐      ┌──────────────┐
│   Client    │─────▶│  FastAPI     │─────▶│   MySQL      │
│  (Browser)  │◀─────│  Backend     │◀─────│  Database    │
└─────────────┘      └──────────────┘      └──────────────┘
     │                      │
     │                      ├─ JWT Auth
     │                      ├─ CORS
     │                      ├─ Logging
     │                      └─ Validation
```

### Database Schema

```sql
account
├── account_id (PK)
├── username (UNIQUE)
├── email (UNIQUE)
├── password (HASHED)
├── role (admin/user)
├── fullname
├── gender
├── date_of_birth
├── phone
├── is_deleted
└── created_at

room
├── room_id (PK)
├── room_code (UNIQUE)
├── room_name
├── capacity
├── building
├── floor
├── equipment
├── create_by_admin
├── status (active/inactive)
└── is_deleted

room_booking
├── booking_id (PK)
├── room_id (FK → room)
├── teacher_id
├── student_id (FK → account)
├── booking_date
├── start_time
├── end_time
├── note
├── approved_by
├── approval_time
├── status (pending/approved/rejected/cancelled)
└── is_deleted
```

---

## Authentication & Authorization

### 1. JWT Authentication

**Cơ chế hoạt động:**

```python
# 1. User đăng nhập
POST /login
Body: username=admin&password=admin123

# 2. Server tạo JWT token
token = jwt.encode({
    "sub": username,
    "exp": datetime.utcnow() + timedelta(minutes=60)
}, SECRET_KEY, algorithm="HS256")

# 3. Client lưu token và gửi kèm mọi request
Authorization: Bearer <token>

# 4. Server verify token
payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
username = payload.get("sub")
```

**Code implementation:**

```python
from jose import jwt, JWTError
from datetime import datetime, timedelta

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=60))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm="HS256")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = db.query(Account).filter(
        Account.username == username, 
        Account.is_deleted == False
    ).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user
```

### 2. Role-Based Authorization

**Roles:**
- `admin`: Toàn quyền (approve/reject bookings, manage rooms)
- `user`: Người dùng thường (create bookings, view rooms)

**Code implementation:**

```python
def require_role(role: str):
    def _checker(user: Account = Depends(get_current_user)):
        if user.role != role:
            raise HTTPException(
                status_code=403, 
                detail="Not enough permissions"
            )
        return user
    return _checker

# Sử dụng
@app.post("/approve")
def approve_booking(
    payload: ApproveRequest, 
    admin: Account = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    # Chỉ admin mới truy cập được
    pass
```

### 3. Password Security

```python
from passlib.context import CryptContext

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Hash password khi đăng ký
hashed = pwd_ctx.hash("plain_password")

# Verify password khi đăng nhập
is_valid = pwd_ctx.verify("plain_password", hashed)
```

---

## API Endpoints

### 1. Authentication APIs

#### POST /register
**Mô tả:** Đăng ký tài khoản mới

**Request:**
```json
{
  "username": "nguyenvana",
  "password": "123456",
  "email": "nguyenvana@example.com",
  "fullname": "Nguyễn Văn A"
}
```

**Response (201):**
```json
{
  "message": "User created",
  "user_id": 5
}
```

**Validation:**
- `username`: 3-128 ký tự, unique
- `password`: tối thiểu 6 ký tự
- `email`: format email hợp lệ, unique

**Code:**
```python
@app.post("/register", status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    hashed = get_password_hash(payload.password)
    user = Account(
        username=payload.username, 
        email=payload.email, 
        password=hashed, 
        fullname=payload.fullname, 
        role="user"
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username or email already exists")
    return {"message": "User created", "user_id": user.account_id}
```

#### POST /login
**Mô tả:** Đăng nhập và nhận JWT token

**Request (Form Data):**
```
username=admin
password=admin123
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Error Responses:**
- `400`: Sai username hoặc password
- `401`: Token không hợp lệ

---

### 2. Room APIs

#### GET /rooms
**Mô tả:** Lấy danh sách phòng

**Query Parameters:**
- `only_active` (boolean, default=true): Chỉ lấy phòng active

**Response (200):**
```json
[
  {
    "room_id": 1,
    "room_code": "A101",
    "room_name": "Phòng học lý thuyết 1",
    "capacity": 50,
    "building": "Tòa A",
    "floor": "Tầng 1",
    "equipment": "Máy chiếu, Bảng thông minh",
    "status": "active"
  }
]
```

**Code:**
```python
@app.get("/rooms", response_model=List[RoomOut])
def get_rooms(db: Session = Depends(get_db), only_active: bool = True):
    q = db.query(Room).filter(Room.is_deleted == False)
    if only_active:
        q = q.filter(Room.status == "active")
    rooms = q.all()
    return rooms
```

---

### 3. Booking APIs

#### POST /bookings
**Mô tả:** Tạo đặt phòng mới (yêu cầu authentication)

**Headers:**
```
Authorization: Bearer <token>
```

**Request:**
```json
{
  "room_id": 1,
  "start_time": "2026-03-10T08:00:00",
  "end_time": "2026-03-10T10:00:00",
  "note": "Học lập trình Python"
}
```

**Response (201):**
```json
{
  "message": "Booking created",
  "booking_id": 10
}
```

**Validation:**
- `end_time` phải sau `start_time`
- Phòng phải tồn tại và active
- Không được trùng lịch với booking khác (status: pending/approved)

**Conflict Detection:**
```python
conflict = db.query(RoomBooking).filter(
    RoomBooking.room_id == booking.room_id,
    RoomBooking.is_deleted == False,
    RoomBooking.status.in_(["pending", "approved"]),
    RoomBooking.start_time < booking.end_time,
    RoomBooking.end_time > booking.start_time
).first()

if conflict:
    raise HTTPException(status_code=409, detail="Time slot already booked")
```

**Error Responses:**
- `401`: Chưa đăng nhập
- `404`: Phòng không tồn tại
- `409`: Trùng lịch

---

### 4. Admin APIs

#### POST /approve
**Mô tả:** Duyệt hoặc từ chối booking (chỉ admin)

**Headers:**
```
Authorization: Bearer <admin_token>
```

**Request:**
```json
{
  "booking_id": 10,
  "action": "approve",
  "note": "Đã kiểm tra và duyệt"
}
```

**Response (200):**
```json
{
  "message": "Booking approved",
  "booking_id": 10
}
```

**Actions:**
- `approve`: Duyệt booking
- `reject`: Từ chối booking

**Validation:**
- Chỉ admin mới được phép
- Kiểm tra conflict trước khi approve
- Cập nhật `approved_by`, `approval_time`, `status`

**Code:**
```python
@app.post("/approve")
def approve_booking(
    payload: ApproveRequest, 
    admin: Account = Depends(require_role("admin")), 
    db: Session = Depends(get_db)
):
    booking = db.query(RoomBooking).filter(
        RoomBooking.booking_id == payload.booking_id, 
        RoomBooking.is_deleted == False
    ).first()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if payload.action == "approve":
        # Double-check conflict
        conflict = db.query(RoomBooking).filter(
            RoomBooking.room_id == booking.room_id,
            RoomBooking.is_deleted == False,
            RoomBooking.status == "approved",
            RoomBooking.booking_id != booking.booking_id,
            RoomBooking.start_time < booking.end_time,
            RoomBooking.end_time > booking.start_time
        ).first()
        
        if conflict:
            raise HTTPException(
                status_code=409, 
                detail="Cannot approve — conflicting approved booking exists"
            )
        
        booking.status = "approved"
        booking.approved_by = admin.account_id
        booking.approval_time = datetime.utcnow()
    else:
        booking.status = "rejected"
        booking.approved_by = admin.account_id
        booking.approval_time = datetime.utcnow()
    
    db.add(booking)
    db.commit()
    return {"message": f"Booking {payload.action}d", "booking_id": booking.booking_id}
```

---

## Middleware & Security

### 1. CORS Middleware

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production: chỉ định domain cụ thể
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 2. Logging Middleware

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

### 3. Rate Limiting (Nâng cao)

**Cài đặt:**
```bash
pip install slowapi
```

**Code:**
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/login")
@limiter.limit("5/minute")  # Tối đa 5 lần/phút
def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends()):
    # ...
    pass
```

### 4. Soft Delete

**Concept:** Không xóa thật dữ liệu, chỉ đánh dấu `is_deleted=True`

```python
# Xóa user
user.is_deleted = True
db.commit()

# Query chỉ lấy user chưa xóa
users = db.query(Account).filter(Account.is_deleted == False).all()
```

**Lợi ích:**
- Có thể khôi phục dữ liệu
- Audit trail
- Tránh lỗi foreign key constraint

---

## Error Handling

### Standard Error Responses

```python
# 400 Bad Request
{
  "detail": "Incorrect username or password"
}

# 401 Unauthorized
{
  "detail": "Could not validate credentials"
}

# 403 Forbidden
{
  "detail": "Not enough permissions"
}

# 404 Not Found
{
  "detail": "Room not found"
}

# 409 Conflict
{
  "detail": "Time slot already booked"
}

# 422 Validation Error
{
  "detail": [
    {
      "loc": ["body", "end_time"],
      "msg": "end_time must be after start_time",
      "type": "value_error"
    }
  ]
}
```

### Custom Exception Handler

```python
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "detail": exc.errors(),
            "body": exc.body
        }
    )
```

---

## Code Examples

### 1. Client-side Login (JavaScript)

```javascript
async function login(username, password) {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    
    const response = await fetch('http://localhost:8000/login', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: formData
    });
    
    if (response.ok) {
        const data = await response.json();
        localStorage.setItem('access_token', data.access_token);
        return data;
    } else {
        throw new Error('Login failed');
    }
}
```

### 2. Authenticated Request

```javascript
async function getRooms() {
    const token = localStorage.getItem('access_token');
    
    const response = await fetch('http://localhost:8000/rooms', {
        headers: {
            'Authorization': `Bearer ${token}`
        }
    });
    
    return await response.json();
}
```

### 3. Create Booking

```javascript
async function createBooking(roomId, startTime, endTime, note) {
    const token = localStorage.getItem('access_token');
    
    const response = await fetch('http://localhost:8000/bookings', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            room_id: roomId,
            start_time: startTime,
            end_time: endTime,
            note: note
        })
    });
    
    if (response.status === 409) {
        throw new Error('Time slot already booked');
    }
    
    return await response.json();
}
```

### 4. Python Client Example

```python
import requests

# Login
response = requests.post('http://localhost:8000/login', data={
    'username': 'admin',
    'password': 'admin123'
})
token = response.json()['access_token']

# Get rooms
headers = {'Authorization': f'Bearer {token}'}
rooms = requests.get('http://localhost:8000/rooms', headers=headers).json()

# Create booking
booking_data = {
    'room_id': 1,
    'start_time': '2026-03-10T08:00:00',
    'end_time': '2026-03-10T10:00:00',
    'note': 'Meeting'
}
response = requests.post(
    'http://localhost:8000/bookings',
    headers=headers,
    json=booking_data
)
```

---

## Testing

### Manual Testing với Swagger UI

1. Mở `http://localhost:8000/docs`
2. Click "Authorize" và nhập token
3. Test các endpoints

### Automated Testing

```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_register():
    response = client.post("/register", json={
        "username": "testuser",
        "password": "123456",
        "email": "test@example.com"
    })
    assert response.status_code == 201

def test_login():
    response = client.post("/login", data={
        "username": "admin",
        "password": "admin123"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

def test_get_rooms():
    response = client.get("/rooms")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
```

---

## Performance & Optimization

### 1. Database Connection Pooling

```python
engine = create_engine(
    DATABASE_URL,
    pool_size=10,        # 10 connections thường trực
    max_overflow=20,     # Tối đa 30 connections
    pool_recycle=3600,   # Recycle sau 1 giờ
    pool_pre_ping=True   # Test connection trước khi dùng
)
```

### 2. Query Optimization

```python
# BAD: N+1 query problem
bookings = db.query(RoomBooking).all()
for booking in bookings:
    room = booking.room  # Thêm 1 query cho mỗi booking

# GOOD: Eager loading
from sqlalchemy.orm import joinedload

bookings = db.query(RoomBooking)\
    .options(joinedload(RoomBooking.room))\
    .all()
```

### 3. Caching (Redis)

```python
import redis
from functools import wraps

redis_client = redis.Redis(host='localhost', port=6379, db=0)

def cache_result(expire=300):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = f"{func.__name__}:{args}:{kwargs}"
            cached = redis_client.get(cache_key)
            
            if cached:
                return json.loads(cached)
            
            result = await func(*args, **kwargs)
            redis_client.setex(cache_key, expire, json.dumps(result))
            return result
        return wrapper
    return decorator

@app.get("/rooms")
@cache_result(expire=60)  # Cache 60 giây
def get_rooms():
    # ...
    pass
```

---

## Deployment

### Production Checklist

- [ ] Đổi `SECRET_KEY` trong .env
- [ ] Cấu hình CORS với domain cụ thể
- [ ] Enable HTTPS
- [ ] Setup rate limiting
- [ ] Configure logging (file + monitoring)
- [ ] Database backup strategy
- [ ] Load balancer (nếu cần)
- [ ] Environment variables secure
- [ ] API documentation updated

### Docker Deployment

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=mysql+pymysql://root:password@db:3306/room_booking
    depends_on:
      - db
  
  db:
    image: mysql:8.0
    environment:
      - MYSQL_ROOT_PASSWORD=password
      - MYSQL_DATABASE=room_booking
    volumes:
      - mysql_data:/var/lib/mysql

volumes:
  mysql_data:
```

---

## Tổng kết

### Nhiệm vụ đã hoàn thành

✅ Authentication (JWT)  
✅ Authorization (role-based)  
✅ API người dùng (register, login)  
✅ API phòng học (get rooms)  
✅ API đặt phòng (create booking)  
✅ Kiểm tra trùng lịch  
✅ API duyệt/hủy (approve/reject)  
✅ Middleware logging  
✅ Validation dữ liệu (Pydantic)  
✅ Xử lý lỗi chuẩn REST  
✅ Soft delete  

### Nhiệm vụ nâng cao (tùy chọn)

⬜ Rate limiting  
⬜ Redis caching  
⬜ Automated testing  
⬜ API versioning  
⬜ WebSocket notifications  

---

**Liên hệ:** Nguyễn Đức Anh - Backend Developer  
**Repository:** [GitHub Link]  
**API Docs:** http://localhost:8000/docs
