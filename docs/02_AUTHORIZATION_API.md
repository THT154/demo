# Authorization API - Phân quyền người dùng

**Sinh viên thực hiện:** Nguyễn Đức Anh  
**Nhiệm vụ:** Authorization (role-based)  
**Ngày hoàn thành:** 2026-03-05

---

## Mục lục

1. [Tổng quan](#tổng-quan)
2. [Role-Based Access Control](#role-based-access-control)
3. [Middleware Implementation](#middleware-implementation)
4. [Protected Endpoints](#protected-endpoints)
5. [Testing](#testing)

---

## Tổng quan

### Mục đích
Authorization (phân quyền) kiểm soát quyền truy cập của người dùng vào các tài nguyên và chức năng trong hệ thống.

### Phân biệt Authentication vs Authorization

```
┌─────────────────────────────────────────────────────────────┐
│  Authentication (Xác thực)                                  │
│  "Bạn là ai?"                                               │
│  → Kiểm tra username/password                               │
│  → Cấp JWT token                                            │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  Authorization (Phân quyền)                                 │
│  "Bạn được phép làm gì?"                                    │
│  → Kiểm tra role (admin/user)                               │
│  → Cho phép/từ chối truy cập                                │
└─────────────────────────────────────────────────────────────┘
```

### Roles trong hệ thống

| Role | Quyền hạn |
|------|-----------|
| **admin** | - Duyệt/từ chối booking<br>- Quản lý phòng<br>- Xem tất cả booking<br>- Quản lý user |
| **user** | - Tạo booking<br>- Xem phòng<br>- Xem booking của mình<br>- Hủy booking của mình |

---

## Role-Based Access Control

### 1. Database Schema

```python
class Account(Base):
    __tablename__ = "account"
    account_id = Column(Integer, primary_key=True)
    username = Column(String(128), unique=True, nullable=False)
    password = Column(String(256), nullable=False)
    role = Column(String(32), default="user")  # "admin" hoặc "user"
    # ...
```

**SQL:**
```sql
CREATE TABLE account (
    account_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(128) UNIQUE NOT NULL,
    password VARCHAR(256) NOT NULL,
    role VARCHAR(32) DEFAULT 'user',
    -- ...
);
```

### 2. Get Current User

```python
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

def get_current_user(
    token: str = Depends(oauth2_scheme), 
    db: Session = Depends(get_db)
) -> Account:
    """
    Dependency để lấy user hiện tại từ JWT token
    
    Args:
        token: JWT token từ Authorization header
        db: Database session
    
    Returns:
        Account object của user hiện tại
    
    Raises:
        HTTPException 401: Token không hợp lệ hoặc user không tồn tại
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, 
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )
    
    try:
        # Decode JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        
        if username is None:
            raise credentials_exception
    
    except JWTError:
        raise credentials_exception
    
    # Lấy user từ database
    user = db.query(Account).filter(
        Account.username == username, 
        Account.is_deleted == False
    ).first()
    
    if user is None:
        raise credentials_exception
    
    return user
```

**Flow:**
```
Client Request
    ↓
Authorization: Bearer <token>
    ↓
oauth2_scheme extracts token
    ↓
jwt.decode(token) → username
    ↓
Query database → user
    ↓
Return user object
```

### 3. Require Role Decorator

```python
def require_role(role: str):
    """
    Dependency factory để kiểm tra role của user
    
    Args:
        role: Role yêu cầu ("admin" hoặc "user")
    
    Returns:
        Dependency function kiểm tra role
    
    Raises:
        HTTPException 403: User không có quyền
    """
    def _checker(user: Account = Depends(get_current_user)):
        if user.role != role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, 
                detail="Not enough permissions"
            )
        return user
    
    return _checker
```

**Giải thích:**
- `require_role("admin")` trả về một dependency function
- Dependency này gọi `get_current_user` trước
- Sau đó kiểm tra `user.role == "admin"`
- Nếu không đúng → raise 403 Forbidden

---

## Middleware Implementation

### 1. Logging Middleware

```python
from datetime import datetime

@app.middleware("http")
async def log_middleware(request: Request, call_next):
    """
    Middleware ghi log mọi request
    
    Log format:
    timestamp - method path - status_code - duration
    """
    start = datetime.utcnow()
    
    # Xử lý request
    response = await call_next(request)
    
    # Tính thời gian xử lý
    duration = (datetime.utcnow() - start).total_seconds()
    
    # Ghi log
    print(
        f"{start.isoformat()} - "
        f"{request.method} {request.url.path} - "
        f"{response.status_code} - "
        f"{duration:.3f}s"
    )
    
    return response
```

**Output example:**
```
2026-03-05T15:22:31.650803 - POST /login - 200 - 0.215s
2026-03-05T15:23:25.942593 - GET /rooms - 200 - 0.045s
2026-03-05T15:24:10.123456 - POST /bookings - 201 - 0.089s
2026-03-05T15:25:00.789012 - POST /approve - 403 - 0.012s
```

**Lợi ích:**
- Debug và troubleshooting
- Performance monitoring
- Audit trail
- Security monitoring

### 2. CORS Middleware

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production: ["https://yourdomain.com"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Giải thích:**
- `allow_origins`: Domains được phép gọi API
- `allow_credentials`: Cho phép gửi cookies/auth headers
- `allow_methods`: HTTP methods được phép (GET, POST, PUT, DELETE)
- `allow_headers`: Headers được phép

**Tại sao cần CORS?**
```
Browser (http://localhost:3000)
    ↓
    Gọi API (http://localhost:8000)
    ↓
Browser block (Same-Origin Policy)
    ↓
CORS middleware cho phép
```

---

## Protected Endpoints

### 1. User-only Endpoint

```python
@app.post("/bookings", status_code=201)
def create_booking(
    booking: BookingCreate,
    user: Account = Depends(get_current_user),  # Yêu cầu login
    db: Session = Depends(get_db)
):
    """
    Tạo booking mới
    
    Yêu cầu: User phải đăng nhập (có token hợp lệ)
    """
    # user.account_id: ID của user hiện tại
    # user.username: Username của user hiện tại
    # user.role: Role của user hiện tại
    
    new_booking = RoomBooking(
        room_id=booking.room_id,
        student_id=user.account_id,  # Lấy từ token
        start_time=booking.start_time,
        end_time=booking.end_time,
        note=booking.note,
        status="pending"
    )
    
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    
    return {
        "message": "Booking created", 
        "booking_id": new_booking.booking_id
    }
```

**Request:**
```bash
curl -X POST http://localhost:8000/bookings \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "room_id": 1,
    "start_time": "2026-03-10T08:00:00",
    "end_time": "2026-03-10T10:00:00"
  }'
```

**Responses:**
- ✅ 201: Booking created (có token hợp lệ)
- ❌ 401: Unauthorized (không có token hoặc token không hợp lệ)

### 2. Admin-only Endpoint

```python
@app.post("/approve")
def approve_booking(
    payload: ApproveRequest, 
    admin: Account = Depends(require_role("admin")),  # Chỉ admin
    db: Session = Depends(get_db)
):
    """
    Duyệt hoặc từ chối booking
    
    Yêu cầu: User phải là admin
    """
    booking = db.query(RoomBooking).filter(
        RoomBooking.booking_id == payload.booking_id,
        RoomBooking.is_deleted == False
    ).first()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if payload.action == "approve":
        booking.status = "approved"
        booking.approved_by = admin.account_id  # Lưu ID admin duyệt
        booking.approval_time = datetime.utcnow()
    else:
        booking.status = "rejected"
        booking.approved_by = admin.account_id
        booking.approval_time = datetime.utcnow()
    
    db.commit()
    
    return {
        "message": f"Booking {payload.action}d",
        "booking_id": booking.booking_id
    }
```

**Request:**
```bash
curl -X POST http://localhost:8000/approve \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "booking_id": 10,
    "action": "approve"
  }'
```

**Responses:**
- ✅ 200: Booking approved (admin token)
- ❌ 401: Unauthorized (không có token)
- ❌ 403: Forbidden (có token nhưng không phải admin)

### 3. Flow so sánh

**User thường:**
```
POST /bookings
    ↓
get_current_user() → user (role="user")
    ↓
✅ Cho phép tạo booking
```

**User thường gọi admin endpoint:**
```
POST /approve
    ↓
get_current_user() → user (role="user")
    ↓
require_role("admin") → user.role != "admin"
    ↓
❌ 403 Forbidden
```

**Admin:**
```
POST /approve
    ↓
get_current_user() → admin (role="admin")
    ↓
require_role("admin") → admin.role == "admin"
    ↓
✅ Cho phép approve
```

---

## Advanced Authorization

### 1. Resource-based Authorization

```python
@app.delete("/bookings/{booking_id}")
def cancel_booking(
    booking_id: int,
    user: Account = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Hủy booking
    
    Quy tắc:
    - User chỉ được hủy booking của mình
    - Admin được hủy bất kỳ booking nào
    """
    booking = db.query(RoomBooking).filter(
        RoomBooking.booking_id == booking_id,
        RoomBooking.is_deleted == False
    ).first()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Kiểm tra quyền
    if user.role != "admin" and booking.student_id != user.account_id:
        raise HTTPException(
            status_code=403, 
            detail="You can only cancel your own bookings"
        )
    
    # Soft delete
    booking.is_deleted = True
    booking.status = "cancelled"
    db.commit()
    
    return {"message": "Booking cancelled"}
```

### 2. Multiple Roles

```python
from typing import List

def require_any_role(roles: List[str]):
    """
    Cho phép nhiều roles
    
    Example: require_any_role(["admin", "teacher"])
    """
    def _checker(user: Account = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Requires one of: {', '.join(roles)}"
            )
        return user
    return _checker

@app.post("/bookings/bulk")
def create_bulk_bookings(
    bookings: List[BookingCreate],
    user: Account = Depends(require_any_role(["admin", "teacher"])),
    db: Session = Depends(get_db)
):
    """
    Tạo nhiều booking cùng lúc
    
    Yêu cầu: Admin hoặc Teacher
    """
    # ...
    pass
```

### 3. Permission-based Authorization

```python
from enum import Enum

class Permission(str, Enum):
    CREATE_BOOKING = "create_booking"
    APPROVE_BOOKING = "approve_booking"
    MANAGE_ROOMS = "manage_rooms"
    MANAGE_USERS = "manage_users"

# Role → Permissions mapping
ROLE_PERMISSIONS = {
    "admin": [
        Permission.CREATE_BOOKING,
        Permission.APPROVE_BOOKING,
        Permission.MANAGE_ROOMS,
        Permission.MANAGE_USERS
    ],
    "teacher": [
        Permission.CREATE_BOOKING,
        Permission.APPROVE_BOOKING
    ],
    "user": [
        Permission.CREATE_BOOKING
    ]
}

def require_permission(permission: Permission):
    def _checker(user: Account = Depends(get_current_user)):
        user_permissions = ROLE_PERMISSIONS.get(user.role, [])
        
        if permission not in user_permissions:
            raise HTTPException(
                status_code=403,
                detail=f"Missing permission: {permission}"
            )
        
        return user
    return _checker

@app.post("/approve")
def approve_booking(
    payload: ApproveRequest,
    user: Account = Depends(require_permission(Permission.APPROVE_BOOKING)),
    db: Session = Depends(get_db)
):
    # Chỉ user có permission APPROVE_BOOKING mới được phép
    pass
```

---

## Testing

### Unit Tests

```python
def test_get_current_user_valid_token():
    # Tạo token hợp lệ
    token = create_access_token(data={"sub": "admin"})
    
    # Gọi API với token
    response = client.get("/rooms", headers={
        "Authorization": f"Bearer {token}"
    })
    
    assert response.status_code == 200

def test_get_current_user_invalid_token():
    # Token không hợp lệ
    response = client.get("/rooms", headers={
        "Authorization": "Bearer invalid_token"
    })
    
    assert response.status_code == 401

def test_get_current_user_no_token():
    # Không có token
    response = client.get("/rooms")
    
    assert response.status_code == 401

def test_require_role_admin_success():
    # Login as admin
    login_response = client.post("/login", data={
        "username": "admin",
        "password": "admin123"
    })
    token = login_response.json()["access_token"]
    
    # Gọi admin endpoint
    response = client.post("/approve", 
        headers={"Authorization": f"Bearer {token}"},
        json={"booking_id": 1, "action": "approve"}
    )
    
    assert response.status_code == 200

def test_require_role_admin_forbidden():
    # Login as user
    login_response = client.post("/login", data={
        "username": "nguyenvana",
        "password": "123456"
    })
    token = login_response.json()["access_token"]
    
    # Gọi admin endpoint
    response = client.post("/approve",
        headers={"Authorization": f"Bearer {token}"},
        json={"booking_id": 1, "action": "approve"}
    )
    
    assert response.status_code == 403
```

### Integration Tests

```python
def test_authorization_flow():
    # 1. Đăng ký user thường
    client.post("/register", json={
        "username": "testuser",
        "password": "123456"
    })
    
    # 2. Login
    login_response = client.post("/login", data={
        "username": "testuser",
        "password": "123456"
    })
    user_token = login_response.json()["access_token"]
    
    # 3. User tạo booking → OK
    response = client.post("/bookings",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "room_id": 1,
            "start_time": "2026-03-10T08:00:00",
            "end_time": "2026-03-10T10:00:00"
        }
    )
    assert response.status_code == 201
    
    # 4. User approve booking → Forbidden
    response = client.post("/approve",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"booking_id": 1, "action": "approve"}
    )
    assert response.status_code == 403
    
    # 5. Admin approve booking → OK
    admin_login = client.post("/login", data={
        "username": "admin",
        "password": "admin123"
    })
    admin_token = admin_login.json()["access_token"]
    
    response = client.post("/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"booking_id": 1, "action": "approve"}
    )
    assert response.status_code == 200
```

---

## Best Practices

### 1. Principle of Least Privilege

```python
# ✅ ĐÚNG: Mặc định role="user"
user = Account(
    username=username,
    password=hashed_password,
    role="user"  # Không ai có quyền admin mặc định
)

# ❌ SAI: Cho phép user tự chọn role
user = Account(
    username=username,
    password=hashed_password,
    role=payload.role  # User có thể tự đặt role="admin"
)
```

### 2. Fail Securely

```python
# ✅ ĐÚNG: Mặc định deny
if user.role != "admin":
    raise HTTPException(status_code=403)

# ❌ SAI: Mặc định allow
if user.role == "user":
    raise HTTPException(status_code=403)
# Nếu role không phải "user" (ví dụ: "guest") → vẫn được phép
```

### 3. Audit Logging

```python
@app.post("/approve")
def approve_booking(
    payload: ApproveRequest,
    admin: Account = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    booking = db.query(RoomBooking).filter(...).first()
    
    # Lưu lại ai đã approve
    booking.approved_by = admin.account_id
    booking.approval_time = datetime.utcnow()
    
    # Log action
    print(f"[AUDIT] Admin {admin.username} {payload.action}d booking {booking.booking_id}")
    
    db.commit()
```

### 4. Separation of Concerns

```python
# ✅ ĐÚNG: Tách authentication và authorization
@app.post("/bookings")
def create_booking(
    booking: BookingCreate,
    user: Account = Depends(get_current_user),  # Authentication
    db: Session = Depends(get_db)
):
    # Authorization logic ở đây
    if user.role == "banned":
        raise HTTPException(status_code=403, detail="Account banned")
    
    # Business logic
    # ...

# ❌ SAI: Trộn lẫn authentication và business logic
@app.post("/bookings")
def create_booking(booking: BookingCreate, db: Session = Depends(get_db)):
    # Phải tự verify token trong mỗi endpoint
    # Code bị duplicate
    pass
```

---

## Tổng kết

### Checklist hoàn thành

✅ Role-based access control (admin/user)  
✅ get_current_user dependency  
✅ require_role decorator  
✅ Logging middleware  
✅ CORS middleware  
✅ Protected endpoints  
✅ Resource-based authorization  
✅ Audit logging  
✅ Unit tests và integration tests  

### Kiến thức đã áp dụng

1. **FastAPI Dependencies**
   - Dependency Injection
   - Nested dependencies
   - Dependency factories

2. **Security**
   - JWT token verification
   - Role-based access control
   - Resource-based authorization
   - Audit trail

3. **Middleware**
   - Request/response logging
   - CORS configuration
   - Error handling

4. **Best Practices**
   - Principle of least privilege
   - Fail securely
   - Separation of concerns
   - Testing

---

**Sinh viên:** Nguyễn Đức Anh  
**Lớp:** [Tên lớp]  
**MSSV:** [Mã số sinh viên]  
**Ngày nộp:** 2026-03-05
