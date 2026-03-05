# Authentication API - Đăng nhập & Đăng ký

**Sinh viên thực hiện:** Nguyễn Đức Anh  
**Nhiệm vụ:** Authentication (JWT), API người dùng  
**Ngày hoàn thành:** 2026-03-05

---

## Mục lục

1. [Tổng quan](#tổng-quan)
2. [POST /register - Đăng ký](#post-register---đăng-ký)
3. [POST /login - Đăng nhập](#post-login---đăng-nhập)
4. [JWT Token Flow](#jwt-token-flow)
5. [Security Implementation](#security-implementation)
6. [Testing](#testing)

---

## Tổng quan

### Mục đích
API Authentication cung cấp 2 chức năng chính:
1. **Đăng ký (Register):** Tạo tài khoản người dùng mới
2. **Đăng nhập (Login):** Xác thực và cấp JWT token

### Công nghệ sử dụng
- **JWT (JSON Web Tokens):** Xác thực stateless
- **Bcrypt:** Hash password an toàn
- **OAuth2PasswordBearer:** Standard OAuth2 flow
- **Pydantic:** Validation dữ liệu đầu vào

### Flow tổng quan

```
┌─────────────┐                    ┌──────────────┐                    ┌──────────────┐
│   Client    │                    │   FastAPI    │                    │    MySQL     │
│  (Browser)  │                    │   Backend    │                    │   Database   │
└─────────────┘                    └──────────────┘                    └──────────────┘
      │                                    │                                    │
      │  1. POST /register                │                                    │
      │  {username, password, email}      │                                    │
      ├──────────────────────────────────>│                                    │
      │                                    │  2. Hash password                  │
      │                                    │     (bcrypt)                       │
      │                                    │                                    │
      │                                    │  3. INSERT INTO account            │
      │                                    ├───────────────────────────────────>│
      │                                    │                                    │
      │                                    │  4. Return user_id                 │
      │                                    │<───────────────────────────────────┤
      │  5. {message, user_id}            │                                    │
      │<──────────────────────────────────┤                                    │
      │                                    │                                    │
      │  6. POST /login                   │                                    │
      │  {username, password}             │                                    │
      ├──────────────────────────────────>│                                    │
      │                                    │  7. SELECT * FROM account          │
      │                                    ├───────────────────────────────────>│
      │                                    │                                    │
      │                                    │  8. Return user data               │
      │                                    │<───────────────────────────────────┤
      │                                    │  9. Verify password                │
      │                                    │     (bcrypt.verify)                │
      │                                    │                                    │
      │                                    │ 10. Create JWT token               │
      │                                    │     (jwt.encode)                   │
      │                                    │                                    │
      │ 11. {access_token, token_type}    │                                    │
      │<──────────────────────────────────┤                                    │
      │                                    │                                    │
      │ 12. Lưu token vào localStorage    │                                    │
      │                                    │                                    │
      │ 13. Gửi request với token         │                                    │
      │  Authorization: Bearer <token>    │                                    │
      ├──────────────────────────────────>│                                    │
      │                                    │ 14. Verify token                   │
      │                                    │     (jwt.decode)                   │
      │                                    │                                    │
      │ 15. Response data                 │                                    │
      │<──────────────────────────────────┤                                    │
```

---

## POST /register - Đăng ký

### Endpoint
```
POST /register
```

### Mô tả
Tạo tài khoản người dùng mới trong hệ thống. Mật khẩu sẽ được hash bằng bcrypt trước khi lưu vào database.

### Request

**Headers:**
```
Content-Type: application/json
```

**Body:**
```json
{
  "username": "nguyenvana",
  "password": "123456",
  "email": "nguyenvana@example.com",
  "fullname": "Nguyễn Văn A"
}
```

**Parameters:**

| Field | Type | Required | Validation | Mô tả |
|-------|------|----------|------------|-------|
| username | string | ✅ | 3-128 ký tự, unique | Tên đăng nhập |
| password | string | ✅ | Tối thiểu 6 ký tự | Mật khẩu |
| email | string | ❌ | Email format, unique | Email người dùng |
| fullname | string | ❌ | - | Họ và tên đầy đủ |

### Response

**Success (201 Created):**
```json
{
  "message": "User created",
  "user_id": 5
}
```

**Error (409 Conflict):**
```json
{
  "detail": "Username or email already exists"
}
```

**Error (422 Validation Error):**
```json
{
  "detail": [
    {
      "loc": ["body", "username"],
      "msg": "ensure this value has at least 3 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

### Code Implementation

```python
from pydantic import BaseModel, Field
from passlib.context import CryptContext
from sqlalchemy.exc import IntegrityError

# Password hashing context
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Pydantic schema cho validation
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=6)
    email: Optional[str] = None
    fullname: Optional[str] = None

# API endpoint
@app.post("/register", status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    # Bước 1: Hash password
    hashed_password = pwd_ctx.hash(payload.password)
    
    # Bước 2: Tạo object Account
    user = Account(
        username=payload.username, 
        email=payload.email, 
        password=hashed_password,  # Lưu password đã hash
        fullname=payload.fullname, 
        role="user"  # Mặc định là user thường
    )
    
    # Bước 3: Thêm vào database
    db.add(user)
    
    try:
        db.commit()  # Lưu vào database
        db.refresh(user)  # Lấy lại data (bao gồm ID)
    except IntegrityError:
        # Xảy ra khi username hoặc email đã tồn tại
        db.rollback()
        raise HTTPException(
            status_code=409, 
            detail="Username or email already exists"
        )
    
    # Bước 4: Trả về kết quả
    return {
        "message": "User created", 
        "user_id": user.account_id
    }
```

### Chi tiết từng bước

#### 1. Validation với Pydantic

```python
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=6)
    email: Optional[str] = None
    fullname: Optional[str] = None
```

**Giải thích:**
- `Field(...)`: Required field (bắt buộc)
- `min_length=3`: Username phải có ít nhất 3 ký tự
- `max_length=128`: Username tối đa 128 ký tự
- `Optional[str]`: Field không bắt buộc, có thể None

**Pydantic tự động:**
- Kiểm tra type (phải là string)
- Kiểm tra length
- Trả về error 422 nếu validation fail

#### 2. Password Hashing với Bcrypt

```python
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
hashed_password = pwd_ctx.hash(payload.password)
```

**Tại sao phải hash password?**
- ❌ **KHÔNG BAO GIỜ** lưu plain text password
- ✅ Hash là one-way function (không thể reverse)
- ✅ Bcrypt có built-in salt (ngẫu nhiên mỗi lần)
- ✅ Bcrypt chậm → khó brute force

**Ví dụ:**
```python
# Input
password = "123456"

# Output (hash)
hashed = "$2b$12$KIXxLVZ5qZ5YQ7Z5YQ7Z5u..."
# Mỗi lần hash sẽ khác nhau (do salt ngẫu nhiên)
```

#### 3. Database Transaction

```python
db.add(user)
try:
    db.commit()
    db.refresh(user)
except IntegrityError:
    db.rollback()
    raise HTTPException(status_code=409, detail="...")
```

**Giải thích:**
- `db.add(user)`: Thêm vào session (chưa lưu DB)
- `db.commit()`: Thực thi SQL INSERT
- `db.refresh(user)`: Lấy lại data từ DB (có ID)
- `IntegrityError`: Lỗi unique constraint (username/email trùng)
- `db.rollback()`: Hủy transaction nếu lỗi

#### 4. Unique Constraint

```python
class Account(Base):
    __tablename__ = "account"
    username = Column(String(128), unique=True, nullable=False, index=True)
    email = Column(String(256), unique=True, nullable=True)
```

**MySQL sẽ tự động:**
- Kiểm tra username đã tồn tại chưa
- Kiểm tra email đã tồn tại chưa
- Raise error nếu trùng

### Testing

**Test case 1: Đăng ký thành công**
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "123456",
    "email": "test@example.com",
    "fullname": "Test User"
  }'
```

**Expected:** 201 Created
```json
{
  "message": "User created",
  "user_id": 5
}
```

**Test case 2: Username đã tồn tại**
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "123456"
  }'
```

**Expected:** 409 Conflict
```json
{
  "detail": "Username or email already exists"
}
```

**Test case 3: Password quá ngắn**
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "123"
  }'
```

**Expected:** 422 Validation Error

---

## POST /login - Đăng nhập

### Endpoint
```
POST /login
```

### Mô tả
Xác thực người dùng và trả về JWT access token. Token này sẽ được sử dụng cho các request tiếp theo.

### Request

**Headers:**
```
Content-Type: application/x-www-form-urlencoded
```

**Body (Form Data):**
```
username=admin
password=admin123
```

**Lưu ý:** Sử dụng `application/x-www-form-urlencoded` theo chuẩn OAuth2

### Response

**Success (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImV4cCI6MTcwOTY0MzYwMH0.abc123...",
  "token_type": "bearer"
}
```

**Error (400 Bad Request):**
```json
{
  "detail": "Incorrect username or password"
}
```

### Code Implementation

```python
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt, JWTError
from datetime import datetime, timedelta

# JWT Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Hàm tạo JWT token
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    
    # Tính thời gian hết hạn
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # Thêm exp claim
    to_encode.update({"exp": expire})
    
    # Encode thành JWT
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# API endpoint
@app.post("/login", response_model=TokenResponse)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: Session = Depends(get_db)
):
    # Bước 1: Tìm user trong database
    user = db.query(Account).filter(
        Account.username == form_data.username, 
        Account.is_deleted == False  # Chỉ lấy user chưa bị xóa
    ).first()
    
    # Bước 2: Kiểm tra user tồn tại và password đúng
    if not user or not pwd_ctx.verify(form_data.password, user.password):
        raise HTTPException(
            status_code=400, 
            detail="Incorrect username or password"
        )
    
    # Bước 3: Tạo JWT token
    access_token = create_access_token(data={"sub": user.username})
    
    # Bước 4: Trả về token
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
```

### Chi tiết từng bước

#### 1. OAuth2PasswordRequestForm

```python
form_data: OAuth2PasswordRequestForm = Depends()
```

**Giải thích:**
- FastAPI tự động parse form data
- Chuẩn OAuth2 password flow
- Tự động validate username và password có tồn tại

**Form data structure:**
```python
form_data.username  # "admin"
form_data.password  # "admin123"
form_data.scope     # Optional
form_data.client_id # Optional
```

#### 2. Query Database

```python
user = db.query(Account).filter(
    Account.username == form_data.username, 
    Account.is_deleted == False
).first()
```

**SQL tương đương:**
```sql
SELECT * FROM account 
WHERE username = 'admin' 
  AND is_deleted = FALSE 
LIMIT 1;
```

**Giải thích:**
- `filter()`: WHERE clause
- `is_deleted == False`: Soft delete check
- `.first()`: Lấy 1 record đầu tiên (hoặc None)

#### 3. Password Verification

```python
if not user or not pwd_ctx.verify(form_data.password, user.password):
    raise HTTPException(status_code=400, detail="Incorrect username or password")
```

**Giải thích:**
- `not user`: Username không tồn tại
- `pwd_ctx.verify()`: So sánh plain password với hash
- Trả về error chung để tránh username enumeration

**Bcrypt verify hoạt động như thế nào?**
```python
# Database có hash
stored_hash = "$2b$12$KIXxLVZ5qZ5YQ7Z5YQ7Z5u..."

# User nhập password
input_password = "123456"

# Bcrypt verify
# 1. Extract salt từ stored_hash
# 2. Hash input_password với salt đó
# 3. So sánh 2 hash
is_valid = pwd_ctx.verify(input_password, stored_hash)
```

#### 4. JWT Token Creation

```python
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=60)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
```

**JWT Structure:**
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9  ← Header
.
eyJzdWIiOiJhZG1pbiIsImV4cCI6MTcwOTY0MzYwMH0  ← Payload
.
abc123...  ← Signature
```

**Header (Base64 decoded):**
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

**Payload (Base64 decoded):**
```json
{
  "sub": "admin",
  "exp": 1709643600
}
```

**Signature:**
```
HMACSHA256(
  base64UrlEncode(header) + "." + base64UrlEncode(payload),
  SECRET_KEY
)
```

**Giải thích claims:**
- `sub` (subject): Username của user
- `exp` (expiration): Thời gian hết hạn (Unix timestamp)

### Testing

**Test case 1: Đăng nhập thành công**
```bash
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"
```

**Expected:** 200 OK
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Test case 2: Sai password**
```bash
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=wrongpassword"
```

**Expected:** 400 Bad Request
```json
{
  "detail": "Incorrect username or password"
}
```

**Test case 3: Username không tồn tại**
```bash
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=notexist&password=123456"
```

**Expected:** 400 Bad Request

---

## JWT Token Flow

### 1. Token Generation (Server)

```python
# Tạo token khi login
token = create_access_token(data={"sub": "admin"})

# Token có dạng: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### 2. Token Storage (Client)

```javascript
// Lưu token vào localStorage
localStorage.setItem('access_token', data.access_token);

// Hoặc sessionStorage (tự động xóa khi đóng tab)
sessionStorage.setItem('access_token', data.access_token);

// Hoặc cookie (secure, httpOnly)
document.cookie = `token=${data.access_token}; Secure; HttpOnly`;
```

### 3. Token Usage (Client)

```javascript
// Gửi token trong header
const token = localStorage.getItem('access_token');

fetch('http://localhost:8000/bookings', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({...})
});
```

### 4. Token Verification (Server)

```python
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

def get_current_user(
    token: str = Depends(oauth2_scheme), 
    db: Session = Depends(get_db)
) -> Account:
    # Bước 1: Decode token
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Bước 2: Lấy user từ database
    user = db.query(Account).filter(
        Account.username == username, 
        Account.is_deleted == False
    ).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user
```

**Sử dụng trong endpoint:**
```python
@app.post("/bookings")
def create_booking(
    booking: BookingCreate,
    user: Account = Depends(get_current_user),  # Tự động verify token
    db: Session = Depends(get_db)
):
    # user đã được authenticate
    # Có thể dùng user.account_id, user.username, user.role
    pass
```

### 5. Token Expiration

```python
# Token hết hạn sau 60 phút
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Khi decode token hết hạn
try:
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
except jwt.ExpiredSignatureError:
    raise HTTPException(status_code=401, detail="Token expired")
```

**Client xử lý token hết hạn:**
```javascript
fetch('http://localhost:8000/bookings', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
})
.then(response => {
  if (response.status === 401) {
    // Token hết hạn → redirect về login
    localStorage.removeItem('access_token');
    window.location.href = '/login.html';
  }
  return response.json();
});
```

---

## Security Implementation

### 1. Password Security

**Best Practices:**
```python
# ✅ ĐÚNG: Dùng bcrypt với cost factor cao
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
hashed = pwd_ctx.hash(password)  # Cost factor mặc định: 12

# ❌ SAI: Dùng hash yếu
import hashlib
hashed = hashlib.md5(password.encode()).hexdigest()  # Dễ crack

# ❌ SAI: Lưu plain text
user.password = password  # KHÔNG BAO GIỜ LÀM THẾ NÀY
```

### 2. JWT Security

**Best Practices:**
```python
# ✅ ĐÚNG: SECRET_KEY phức tạp, lưu trong .env
SECRET_KEY = os.getenv("SECRET_KEY")  # Ví dụ: "a8f5f167f44f4964e6c998dee827110c"

# ❌ SAI: SECRET_KEY đơn giản
SECRET_KEY = "secret"  # Dễ đoán

# ✅ ĐÚNG: Token có expiration
to_encode.update({"exp": expire})

# ❌ SAI: Token không hết hạn
# Token sẽ valid mãi mãi
```

### 3. SQL Injection Prevention

**SQLAlchemy ORM tự động prevent:**
```python
# ✅ ĐÚNG: Dùng ORM
user = db.query(Account).filter(Account.username == username).first()

# ❌ SAI: Raw SQL với string concatenation
query = f"SELECT * FROM account WHERE username = '{username}'"
# Nếu username = "admin' OR '1'='1" → SQL injection
```

### 4. Timing Attack Prevention

```python
# ✅ ĐÚNG: Error message chung
if not user or not pwd_ctx.verify(password, user.password):
    raise HTTPException(status_code=400, detail="Incorrect username or password")

# ❌ SAI: Error message cụ thể
if not user:
    raise HTTPException(status_code=400, detail="Username not found")
if not pwd_ctx.verify(password, user.password):
    raise HTTPException(status_code=400, detail="Wrong password")
# Attacker có thể enumerate username
```

### 5. Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/login")
@limiter.limit("5/minute")  # Tối đa 5 lần/phút
def login(request: Request, ...):
    # Prevent brute force attack
    pass
```

---

## Testing

### Unit Tests

```python
from fastapi.testclient import TestClient

client = TestClient(app)

def test_register_success():
    response = client.post("/register", json={
        "username": "testuser",
        "password": "123456",
        "email": "test@example.com"
    })
    assert response.status_code == 201
    assert "user_id" in response.json()

def test_register_duplicate_username():
    # Đăng ký lần 1
    client.post("/register", json={
        "username": "testuser",
        "password": "123456"
    })
    
    # Đăng ký lần 2 với cùng username
    response = client.post("/register", json={
        "username": "testuser",
        "password": "654321"
    })
    assert response.status_code == 409

def test_login_success():
    response = client.post("/login", data={
        "username": "admin",
        "password": "admin123"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

def test_login_wrong_password():
    response = client.post("/login", data={
        "username": "admin",
        "password": "wrongpassword"
    })
    assert response.status_code == 400
```

### Integration Tests

```python
def test_full_auth_flow():
    # 1. Đăng ký
    register_response = client.post("/register", json={
        "username": "newuser",
        "password": "123456"
    })
    assert register_response.status_code == 201
    
    # 2. Đăng nhập
    login_response = client.post("/login", data={
        "username": "newuser",
        "password": "123456"
    })
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    
    # 3. Sử dụng token
    headers = {"Authorization": f"Bearer {token}"}
    rooms_response = client.get("/rooms", headers=headers)
    assert rooms_response.status_code == 200
```

---

## Tổng kết

### Checklist hoàn thành

✅ POST /register - Đăng ký tài khoản  
✅ POST /login - Đăng nhập và nhận JWT token  
✅ Password hashing với Bcrypt  
✅ JWT token generation và verification  
✅ Input validation với Pydantic  
✅ Error handling chuẩn REST  
✅ Security best practices  
✅ Unit tests và integration tests  

### Kiến thức đã áp dụng

1. **FastAPI Framework**
   - Dependency Injection
   - Pydantic validation
   - OAuth2 password flow

2. **Security**
   - Bcrypt password hashing
   - JWT authentication
   - SQL injection prevention
   - Timing attack prevention

3. **Database**
   - SQLAlchemy ORM
   - Transaction management
   - Unique constraints

4. **Best Practices**
   - RESTful API design
   - Error handling
   - Code documentation
   - Testing

---

**Sinh viên:** Nguyễn Đức Anh  
**Lớp:** [Tên lớp]  
**MSSV:** [Mã số sinh viên]  
**Ngày nộp:** 2026-03-05
