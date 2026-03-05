# Room Booking API - Phần API Routes

**Sinh viên:** Nguyễn Đức Anh  
**Nhiệm vụ:** Authentication, Authorization, API Endpoints  
**File code:** `api_routes.py`

---

## Phân chia công việc

### Phần của em (API Routes):
✅ `api_routes.py` - Tất cả API endpoints
- Authentication (JWT)
- Authorization (role-based)
- API người dùng (register, login)
- API phòng học (get rooms)
- API đặt phòng (create booking)
- API duyệt/hủy (approve/reject)
- Middleware (logging, CORS)
- Validation (Pydantic schemas)

### Phần của nhóm khác (Database):
📦 `database_models.py` - Database models và connection
- SQLAlchemy models (Account, Room, RoomBooking)
- Database connection
- ORM relationships

---

## Cấu trúc file api_routes.py

```python
# 1. Imports và Configuration
from fastapi import FastAPI, Depends, HTTPException
from jose import jwt
from passlib.context import CryptContext
# ...

# 2. Password & JWT Functions
def get_password_hash(pw: str) -> str
def verify_password(plain: str, hashed: str) -> bool
def create_access_token(data: dict) -> str

# 3. Pydantic Schemas
class TokenResponse(BaseModel)
class RegisterRequest(BaseModel)
class RoomOut(BaseModel)
class BookingCreate(BaseModel)
class ApproveRequest(BaseModel)

# 4. Helper Functions
def get_db()
def get_current_user()
def require_role(role: str)

# 5. FastAPI App & Middleware
app = FastAPI()
@app.middleware("http")
async def log_middleware()

# 6. API Routes
@app.post("/register")
@app.post("/login")
@app.get("/rooms")
@app.post("/bookings")
@app.post("/approve")
```

---

## Các chức năng đã implement

### 1. Authentication (JWT)

**Password Hashing:**
```python
def get_password_hash(pw: str) -> str:
    """Hash password bằng bcrypt"""
    return pwd_ctx.hash(pw)

def verify_password(plain: str, hashed: str) -> bool:
    """Verify password với hash"""
    return pwd_ctx.verify(plain, hashed)
```

**JWT Token:**
```python
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Tạo JWT access token với expiration"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=60))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
```

### 2. Authorization (Role-based)

**Get Current User:**
```python
def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)):
    """Lấy user từ JWT token"""
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    username = payload.get("sub")
    user = db.query(Account).filter(Account.username == username).first()
    return user
```

**Require Role:**
```python
def require_role(role: str):
    """Kiểm tra role của user"""
    def _checker(user: Account = Depends(get_current_user)):
        if user.role != role:
            raise HTTPException(status_code=403, detail="Not enough permissions")
        return user
    return _checker
```

### 3. Validation (Pydantic)

**Register Request:**
```python
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=6)
    email: Optional[str] = None
    fullname: Optional[str] = None
```

**Booking Create:**
```python
class BookingCreate(BaseModel):
    room_id: int
    start_time: datetime
    end_time: datetime
    note: Optional[str] = None
    
    @validator("end_time")
    def end_after_start(cls, v, values):
        if "start_time" in values and v <= values["start_time"]:
            raise ValueError("end_time must be after start_time")
        return v
```

### 4. Middleware

**Logging Middleware:**
```python
@app.middleware("http")
async def log_middleware(request: Request, call_next):
    """Ghi log mọi request"""
    start = datetime.utcnow()
    response = await call_next(request)
    duration = (datetime.utcnow() - start).total_seconds()
    print(f"{start.isoformat()} - {request.method} {request.url.path} - "
          f"{response.status_code} - {duration:.3f}s")
    return response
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

### 5. API Endpoints

#### POST /register
```python
@app.post("/register", status_code=201)
def register(payload: RegisterRequest, db = Depends(get_db)):
    """Đăng ký tài khoản mới"""
    hashed = get_password_hash(payload.password)
    user = Account(username=payload.username, password=hashed, role="user")
    db.add(user)
    db.commit()
    return {"message": "User created", "user_id": user.account_id}
```

#### POST /login
```python
@app.post("/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db = Depends(get_db)):
    """Đăng nhập và nhận JWT token"""
    user = db.query(Account).filter(Account.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    token = create_access_token(data={"sub": user.username})
    return {"access_token": token}
```

#### GET /rooms
```python
@app.get("/rooms", response_model=List[RoomOut])
def get_rooms(db = Depends(get_db), only_active: bool = True):
    """Lấy danh sách phòng"""
    q = db.query(Room).filter(Room.is_deleted == False)
    if only_active:
        q = q.filter(Room.status == "active")
    return q.all()
```

#### POST /bookings
```python
@app.post("/bookings", status_code=201)
def create_booking(
    booking: BookingCreate,
    user: Account = Depends(get_current_user),
    db = Depends(get_db)
):
    """Tạo booking mới (yêu cầu authentication)"""
    # Kiểm tra phòng tồn tại
    room = db.query(Room).filter(Room.room_id == booking.room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Kiểm tra conflict
    conflict = db.query(RoomBooking).filter(
        RoomBooking.room_id == booking.room_id,
        RoomBooking.status.in_(["pending", "approved"]),
        RoomBooking.start_time < booking.end_time,
        RoomBooking.end_time > booking.start_time
    ).first()
    if conflict:
        raise HTTPException(status_code=409, detail="Time slot already booked")
    
    # Tạo booking
    new_booking = RoomBooking(
        room_id=booking.room_id,
        student_id=user.account_id,
        start_time=booking.start_time,
        end_time=booking.end_time,
        status="pending"
    )
    db.add(new_booking)
    db.commit()
    return {"message": "Booking created", "booking_id": new_booking.booking_id}
```

#### POST /approve
```python
@app.post("/approve")
def approve_booking(
    payload: ApproveRequest, 
    admin: Account = Depends(require_role("admin")), 
    db = Depends(get_db)
):
    """Duyệt/từ chối booking (chỉ admin)"""
    booking = db.query(RoomBooking).filter(
        RoomBooking.booking_id == payload.booking_id
    ).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if payload.action == "approve":
        booking.status = "approved"
        booking.approved_by = admin.account_id
        booking.approval_time = datetime.utcnow()
    else:
        booking.status = "rejected"
        booking.approved_by = admin.account_id
        booking.approval_time = datetime.utcnow()
    
    db.commit()
    return {"message": f"Booking {payload.action}d"}
```

---

## Công nghệ sử dụng

### Core
- **FastAPI**: Web framework
- **Pydantic**: Data validation
- **Python-JOSE**: JWT implementation
- **Passlib**: Password hashing (Bcrypt)

### Security
- **JWT**: Stateless authentication
- **Bcrypt**: Password hashing
- **OAuth2**: Standard authentication flow

### Middleware
- **CORS**: Cross-Origin Resource Sharing
- **Logging**: Request/response logging

---

## Testing

### Manual Testing
```bash
# 1. Đăng ký
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"123456"}'

# 2. Đăng nhập
curl -X POST http://localhost:8000/login \
  -d "username=testuser&password=123456"

# 3. Lấy rooms (với token)
curl -X GET http://localhost:8000/rooms \
  -H "Authorization: Bearer <token>"

# 4. Tạo booking
curl -X POST http://localhost:8000/bookings \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "room_id": 1,
    "start_time": "2026-03-10T08:00:00",
    "end_time": "2026-03-10T10:00:00"
  }'

# 5. Approve booking (admin)
curl -X POST http://localhost:8000/approve \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{"booking_id": 1, "action": "approve"}'
```

### Swagger UI
```
http://localhost:8000/docs
```

---

## Chạy ứng dụng

### Cách 1: Chạy file gốc (main.py)
```bash
python -m uvicorn main:app --reload
```

### Cách 2: Chạy file API riêng
```bash
python -m uvicorn api_routes:app --reload
```

---

## Điểm nổi bật

### 1. Security
✅ Password hashing với Bcrypt  
✅ JWT token với expiration  
✅ Role-based authorization  
✅ SQL injection prevention (ORM)  
✅ CORS configuration  

### 2. Code Quality
✅ Type hints đầy đủ  
✅ Docstrings cho mọi function  
✅ Pydantic validation  
✅ Error handling chuẩn REST  
✅ Logging middleware  

### 3. Best Practices
✅ Dependency Injection  
✅ Separation of Concerns  
✅ DRY (Don't Repeat Yourself)  
✅ RESTful API design  
✅ Soft delete pattern  

---

## Tài liệu chi tiết

Xem thêm trong thư mục `docs/`:
- `01_AUTHENTICATION_API.md` - Chi tiết về Authentication
- `02_AUTHORIZATION_API.md` - Chi tiết về Authorization
- `FAQ_DEFENSE.md` - Câu hỏi thường gặp
- `ORM_EXPLANATION.md` - Giải thích ORM models

---

**Sinh viên:** Nguyễn Đức Anh  
**Lớp:** [Tên lớp]  
**MSSV:** [Mã số sinh viên]  
**Ngày hoàn thành:** 2026-03-05
