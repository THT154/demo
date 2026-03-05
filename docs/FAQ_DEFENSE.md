# Câu hỏi thường gặp trong buổi báo cáo - Room Booking API

**Sinh viên:** Nguyễn Đức Anh  
**Mục đích:** Chuẩn bị cho buổi vấn đáp

---

## Phần 1: Câu hỏi về Authentication

### Q1: "Em giải thích JWT là gì và tại sao dùng JWT?"

**Trả lời:**

JWT (JSON Web Token) là một chuẩn mở (RFC 7519) để truyền thông tin an toàn giữa các bên dưới dạng JSON object.

**Cấu trúc JWT gồm 3 phần:**
```
Header.Payload.Signature
```

**Ví dụ thực tế trong code:**
```python
# Tạo token
token = jwt.encode({
    "sub": "admin",           # Subject (username)
    "exp": 1709643600         # Expiration time
}, SECRET_KEY, algorithm="HS256")
```

**Tại sao dùng JWT?**
1. **Stateless:** Server không cần lưu session, dễ scale
2. **Self-contained:** Token chứa đủ thông tin (username, role)
3. **Secure:** Có signature để verify không bị giả mạo
4. **Cross-domain:** Dùng được cho mobile app, SPA

**So sánh với Session:**
- Session: Server lưu session_id → cần database/Redis
- JWT: Client lưu token → server chỉ verify

---

### Q2: "Làm sao đảm bảo password an toàn?"

**Trả lời:**

Em sử dụng **Bcrypt** để hash password với các đặc điểm:

**1. One-way hash:**
```python
hashed = pwd_ctx.hash("123456")
# Output: $2b$12$KIXxLVZ5qZ5YQ7Z5YQ7Z5u...
# Không thể reverse về "123456"
```

**2. Salt tự động:**
- Mỗi lần hash cùng 1 password → kết quả khác nhau
- Salt ngẫu nhiên được embed trong hash

**3. Cost factor:**
- Mặc định: 12 rounds
- Càng cao càng chậm → khó brute force

**4. Verify:**
```python
is_valid = pwd_ctx.verify("123456", hashed)
# Bcrypt extract salt từ hash và so sánh
```

**Tại sao không dùng MD5/SHA256?**
- MD5/SHA256 quá nhanh → dễ brute force
- Không có salt tự động
- Bcrypt được thiết kế cho password

---


### Q3: "Token hết hạn thì xử lý như thế nào?"

**Trả lời:**

**Server side:**
```python
# Set expiration khi tạo token
expire = datetime.utcnow() + timedelta(minutes=60)
to_encode.update({"exp": expire})
```

**Client side:**
```javascript
// Khi gọi API
fetch('/bookings', {
    headers: {'Authorization': `Bearer ${token}`}
})
.then(response => {
    if (response.status === 401) {
        // Token hết hạn
        localStorage.removeItem('access_token');
        window.location.href = '/login.html';
    }
})
```

**Giải pháp nâng cao (nếu hỏi thêm):**
- Implement Refresh Token
- Access token: 15 phút
- Refresh token: 7 ngày
- Khi access token hết hạn → dùng refresh token để lấy token mới

---

### Q4: "Tại sao dùng OAuth2PasswordRequestForm?"

**Trả lời:**

OAuth2PasswordRequestForm là chuẩn OAuth2 Password Flow.

**Lợi ích:**
1. **Chuẩn hóa:** Theo RFC 6749
2. **Tự động parse:** FastAPI tự động parse form data
3. **Swagger UI:** Tự động tạo form login trong /docs
4. **Type safety:** Có validation sẵn

**Code:**
```python
@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # form_data.username
    # form_data.password
    # Không cần parse thủ công
```

**Content-Type:**
```
application/x-www-form-urlencoded
```
Không phải JSON vì đây là chuẩn OAuth2.

---

## Phần 2: Câu hỏi về Authorization

### Q5: "Phân biệt Authentication và Authorization?"

**Trả lời:**

**Authentication (Xác thực):**
- "Bạn là ai?"
- Kiểm tra username/password
- Cấp token

**Authorization (Phân quyền):**
- "Bạn được phép làm gì?"
- Kiểm tra role/permission
- Cho phép/từ chối truy cập

**Ví dụ thực tế:**
```python
# Authentication
@app.post("/bookings")
def create_booking(
    user: Account = Depends(get_current_user)  # Xác thực
):
    # user đã được xác thực
    pass

# Authorization
@app.post("/approve")
def approve_booking(
    admin: Account = Depends(require_role("admin"))  # Phân quyền
):
    # Chỉ admin mới vào được
    pass
```

---

### Q6: "Giải thích cơ chế Dependency Injection trong FastAPI?"

**Trả lời:**

Dependency Injection là pattern cho phép inject dependencies vào function.

**Ví dụ:**
```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/bookings")
def create_booking(
    booking: BookingCreate,
    db: Session = Depends(get_db)  # Inject db
):
    # FastAPI tự động gọi get_db() và pass vào
    pass
```

**Lợi ích:**
1. **Reusable:** Dùng lại logic (get_db, get_current_user)
2. **Testable:** Dễ mock dependencies khi test
3. **Clean code:** Tách biệt concerns

**Nested dependencies:**
```python
def get_current_user(
    token: str = Depends(oauth2_scheme),  # Dependency 1
    db: Session = Depends(get_db)         # Dependency 2
):
    # FastAPI tự động resolve cả 2
    pass
```

---

### Q7: "Tại sao dùng Soft Delete thay vì xóa thật?"

**Trả lời:**

Soft Delete là đánh dấu `is_deleted=True` thay vì DELETE.

**Lợi ích:**
1. **Khôi phục dữ liệu:** Có thể undo
2. **Audit trail:** Biết ai xóa, khi nào
3. **Foreign key:** Tránh lỗi constraint
4. **Compliance:** Một số quy định yêu cầu giữ data

**Implementation:**
```python
# Xóa
user.is_deleted = True
db.commit()

# Query (luôn filter is_deleted)
users = db.query(Account).filter(
    Account.is_deleted == False
).all()
```

**Trade-off:**
- Tốn storage hơn
- Query phức tạp hơn (phải filter)
- Cần cleanup định kỳ

---

## Phần 3: Câu hỏi về Database

### Q8: "Giải thích cách kiểm tra trùng lịch?"

**Trả lời:**

**Algorithm:**
2 khoảng thời gian overlap khi:
```
start1 < end2 AND end1 > start2
```

**Code:**
```python
conflict = db.query(RoomBooking).filter(
    RoomBooking.room_id == booking.room_id,
    RoomBooking.status.in_(["pending", "approved"]),
    RoomBooking.start_time < booking.end_time,
    RoomBooking.end_time > booking.start_time
).first()
```

**Ví dụ:**
```
Booking 1: 08:00 - 10:00
Booking 2: 09:00 - 11:00
→ 08:00 < 11:00 AND 10:00 > 09:00 → Overlap ✓

Booking 1: 08:00 - 10:00
Booking 2: 10:00 - 12:00
→ 08:00 < 12:00 AND 10:00 > 10:00 → Không overlap ✗
```

**Tại sao kiểm tra 2 lần?**
1. Khi tạo booking: Kiểm tra conflict
2. Khi approve: Kiểm tra lại (có thể có booking khác được approve trong lúc đó)

---

### Q9: "Tại sao dùng SQLAlchemy ORM thay vì raw SQL?"

**Trả lời:**

**Lợi ích ORM:**

1. **SQL Injection Prevention:**
```python
# ORM - An toàn
user = db.query(Account).filter(
    Account.username == username
).first()

# Raw SQL - Nguy hiểm
query = f"SELECT * FROM account WHERE username = '{username}'"
# Nếu username = "admin' OR '1'='1" → SQL injection
```

2. **Database agnostic:**
- Đổi MySQL → PostgreSQL: chỉ đổi connection string
- ORM tự động generate SQL phù hợp

3. **Type safety:**
- IDE autocomplete
- Catch lỗi sớm

4. **Relationship:**
```python
booking.room.room_name  # Tự động join
```

**Trade-off:**
- Performance: ORM chậm hơn raw SQL một chút
- Complex query: Khó viết query phức tạp

---

### Q10: "Transaction trong SQLAlchemy hoạt động thế nào?"

**Trả lời:**

**ACID Properties:**
- **Atomicity:** All or nothing
- **Consistency:** Data hợp lệ
- **Isolation:** Transactions độc lập
- **Durability:** Data được lưu vĩnh viễn

**Code:**
```python
db.add(user)
try:
    db.commit()  # Lưu vào database
    db.refresh(user)  # Lấy lại data (có ID)
except IntegrityError:
    db.rollback()  # Hủy transaction
    raise HTTPException(...)
```

**Ví dụ thực tế:**
```python
# Tạo booking và update room status
booking = RoomBooking(...)
db.add(booking)

room.last_booking_time = datetime.utcnow()
db.add(room)

db.commit()  # Cả 2 operations thành công hoặc cả 2 fail
```

---

## Phần 4: Câu hỏi về Security

### Q11: "Làm sao ngăn chặn SQL Injection?"

**Trả lời:**

**1. Dùng ORM (SQLAlchemy):**
```python
# An toàn - ORM tự động escape
user = db.query(Account).filter(
    Account.username == username
).first()
```

**2. Parameterized queries (nếu dùng raw SQL):**
```python
# An toàn
cursor.execute(
    "SELECT * FROM account WHERE username = %s",
    (username,)
)

# Nguy hiểm
cursor.execute(
    f"SELECT * FROM account WHERE username = '{username}'"
)
```

**3. Input validation:**
```python
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=128)
    # Pydantic tự động validate
```

---

### Q12: "Làm sao ngăn chặn Brute Force Attack?"

**Trả lời:**

**1. Rate Limiting:**
```python
@app.post("/login")
@limiter.limit("5/minute")  # Tối đa 5 lần/phút
def login(...):
    pass
```

**2. Account Lockout:**
```python
if user.failed_login_attempts >= 5:
    raise HTTPException(
        status_code=403,
        detail="Account locked. Try again in 15 minutes"
    )
```

**3. CAPTCHA:**
- Sau 3 lần fail → yêu cầu CAPTCHA

**4. Slow hash (Bcrypt):**
- Bcrypt chậm → khó brute force offline

**5. Monitoring:**
- Log failed login attempts
- Alert khi có nhiều attempts từ 1 IP

---

### Q13: "CORS là gì và tại sao cần?"

**Trả lời:**

**CORS (Cross-Origin Resource Sharing):**

**Same-Origin Policy:**
```
Frontend: http://localhost:3000
Backend:  http://localhost:8000
→ Khác origin → Browser block
```

**CORS Middleware:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Cho phép mọi origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Production:**
```python
allow_origins=[
    "https://yourdomain.com",
    "https://app.yourdomain.com"
]
```

**Tại sao cần?**
- Browser security feature
- Ngăn malicious site gọi API của bạn
- CORS cho phép specific origins

---

## Phần 5: Câu hỏi về Code Quality

### Q14: "Tại sao dùng Pydantic?"

**Trả lời:**

Pydantic là thư viện validation dữ liệu.

**Lợi ích:**

1. **Automatic validation:**
```python
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=6)

# FastAPI tự động validate
# Nếu fail → 422 Validation Error
```

2. **Type hints:**
```python
def register(payload: RegisterRequest):
    # IDE biết payload.username là string
    # Autocomplete
```

3. **Documentation:**
- Swagger UI tự động generate schema
- Có example values

4. **Serialization:**
```python
class RoomOut(BaseModel):
    room_id: int
    room_name: str
    
    class Config:
        from_attributes = True  # Convert ORM → JSON
```

---

### Q15: "Giải thích Middleware trong FastAPI?"

**Trả lời:**

Middleware là function chạy trước/sau mỗi request.

**Logging Middleware:**
```python
@app.middleware("http")
async def log_middleware(request: Request, call_next):
    start = datetime.utcnow()
    
    # Xử lý request
    response = await call_next(request)
    
    # Log sau khi xử lý
    duration = (datetime.utcnow() - start).total_seconds()
    print(f"{request.method} {request.url.path} - {duration:.3f}s")
    
    return response
```

**Use cases:**
- Logging
- Authentication
- CORS
- Rate limiting
- Error handling
- Performance monitoring

**Order:**
```
Request → Middleware 1 → Middleware 2 → Endpoint
Response ← Middleware 1 ← Middleware 2 ← Endpoint
```

---

## Phần 6: Câu hỏi về Testing

### Q16: "Em test API như thế nào?"

**Trả lời:**

**1. Manual Testing:**
- Swagger UI: `http://localhost:8000/docs`
- Postman/Insomnia
- curl commands

**2. Unit Tests:**
```python
from fastapi.testclient import TestClient

client = TestClient(app)

def test_register_success():
    response = client.post("/register", json={
        "username": "testuser",
        "password": "123456"
    })
    assert response.status_code == 201
    assert "user_id" in response.json()
```

**3. Integration Tests:**
```python
def test_full_flow():
    # Đăng ký
    register_response = client.post("/register", ...)
    
    # Đăng nhập
    login_response = client.post("/login", ...)
    token = login_response.json()["access_token"]
    
    # Tạo booking
    booking_response = client.post("/bookings",
        headers={"Authorization": f"Bearer {token}"},
        json={...}
    )
    assert booking_response.status_code == 201
```

**Test coverage:**
- Happy path: Các case thành công
- Error cases: Validation errors, conflicts
- Edge cases: Token hết hạn, user không tồn tại

---

### Q17: "Làm sao đảm bảo code quality?"

**Trả lời:**

**1. Code structure:**
- Tách concerns: models, schemas, dependencies
- DRY (Don't Repeat Yourself)
- SOLID principles

**2. Documentation:**
- Docstrings cho functions
- Comments cho logic phức tạp
- API documentation (Swagger)

**3. Error handling:**
- Try-except blocks
- Proper HTTP status codes
- Meaningful error messages

**4. Security:**
- Input validation
- SQL injection prevention
- Password hashing
- JWT expiration

**5. Testing:**
- Unit tests
- Integration tests
- Manual testing

**6. Code review:**
- Peer review
- Follow conventions
- Use linter (pylint, black)

---

## Phần 7: Câu hỏi về Deployment

### Q18: "Deploy API lên production như thế nào?"

**Trả lời:**

**1. Environment:**
```env
# Development
DATABASE_URL=mysql://localhost:3306/room_booking
SECRET_KEY=dev-secret-key

# Production
DATABASE_URL=mysql://prod-server:3306/room_booking
SECRET_KEY=<strong-random-key>
```

**2. Server:**
```bash
# Development
uvicorn main:app --reload

# Production
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

**3. Reverse Proxy (Nginx):**
```nginx
server {
    listen 80;
    server_name api.yourdomain.com;
    
    location / {
        proxy_pass http://localhost:8000;
    }
}
```

**4. HTTPS:**
- Let's Encrypt SSL certificate
- Redirect HTTP → HTTPS

**5. Docker:**
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0"]
```

**6. Monitoring:**
- Logging (file + cloud)
- Error tracking (Sentry)
- Performance monitoring

---

### Q19: "Làm sao scale API khi có nhiều users?"

**Trả lời:**

**1. Horizontal Scaling:**
```
Load Balancer
    ↓
API Server 1
API Server 2
API Server 3
    ↓
Database
```

**2. Database:**
- Connection pooling
- Read replicas
- Indexing
- Query optimization

**3. Caching:**
```python
# Redis cache
@cache_result(expire=60)
def get_rooms():
    # Cache 60 giây
    pass
```

**4. CDN:**
- Static files (images, CSS, JS)

**5. Async:**
```python
@app.get("/rooms")
async def get_rooms():
    # Non-blocking I/O
    pass
```

**6. Rate Limiting:**
- Ngăn abuse
- Protect resources

---

## Phần 8: Câu hỏi tình huống

### Q20: "Nếu có 2 users cùng book 1 phòng cùng lúc thì sao?"

**Trả lời:**

**Race Condition:**
```
User A: Check conflict → OK → Create booking
User B: Check conflict → OK → Create booking
→ Cả 2 đều thành công → Conflict!
```

**Giải pháp:**

**1. Database Transaction + Lock:**
```python
# Pessimistic locking
booking = db.query(RoomBooking).filter(...).with_for_update().first()
```

**2. Unique Constraint:**
```sql
CREATE UNIQUE INDEX idx_room_time 
ON room_booking(room_id, start_time, end_time)
WHERE status IN ('pending', 'approved');
```

**3. Optimistic Locking:**
```python
class RoomBooking(Base):
    version = Column(Integer, default=0)
    
# Khi update
booking.version += 1
# Nếu version khác → conflict
```

**4. Double-check khi approve:**
```python
# Kiểm tra lại conflict trước khi approve
conflict = db.query(RoomBooking).filter(...).first()
if conflict:
    raise HTTPException(status_code=409)
```

---

### Q21: "User quên password thì xử lý sao?"

**Trả lời:**

**Flow:**
```
1. User click "Forgot Password"
2. Nhập email
3. Server tạo reset token (JWT)
4. Gửi email với link reset
5. User click link → nhập password mới
6. Server verify token → update password
```

**Code:**
```python
@app.post("/forgot-password")
def forgot_password(email: str, db: Session = Depends(get_db)):
    user = db.query(Account).filter(Account.email == email).first()
    if not user:
        # Không reveal user tồn tại hay không
        return {"message": "If email exists, reset link sent"}
    
    # Tạo reset token (expire 15 phút)
    reset_token = create_access_token(
        data={"sub": user.username, "type": "reset"},
        expires_delta=timedelta(minutes=15)
    )
    
    # Gửi email
    send_email(
        to=email,
        subject="Reset Password",
        body=f"Click here: https://domain.com/reset?token={reset_token}"
    )
    
    return {"message": "Reset link sent"}

@app.post("/reset-password")
def reset_password(
    token: str,
    new_password: str,
    db: Session = Depends(get_db)
):
    # Verify token
    payload = jwt.decode(token, SECRET_KEY)
    if payload.get("type") != "reset":
        raise HTTPException(status_code=400)
    
    # Update password
    user = db.query(Account).filter(
        Account.username == payload["sub"]
    ).first()
    user.password = get_password_hash(new_password)
    db.commit()
    
    return {"message": "Password reset successfully"}
```

---

## Tips cho buổi báo cáo

### Chuẩn bị

1. **Hiểu code của mình:**
   - Đọc lại code
   - Chạy thử và test
   - Hiểu tại sao làm như vậy

2. **Chuẩn bị demo:**
   - Server chạy sẵn
   - Swagger UI mở sẵn
   - Có data mẫu

3. **Chuẩn bị slides:**
   - Architecture diagram
   - Database schema
   - API endpoints
   - Demo screenshots

### Trong buổi báo cáo

1. **Tự tin:**
   - Nói rõ ràng, không nhanh
   - Nhìn vào giáo viên
   - Không đọc slides

2. **Trả lời câu hỏi:**
   - Nghe kỹ câu hỏi
   - Suy nghĩ trước khi trả lời
   - Trả lời ngắn gọn, đúng trọng tâm
   - Nếu không biết: "Em chưa tìm hiểu phần này"

3. **Demo:**
   - Giải thích từng bước
   - Show code và kết quả
   - Xử lý lỗi nếu có

4. **Thái độ:**
   - Lịch sự
   - Khiêm tốn
   - Sẵn sàng học hỏi

### Câu trả lời mẫu khi không biết

"Em chưa tìm hiểu sâu về phần này, nhưng em nghĩ [đưa ra suy luận]. Em sẽ tìm hiểu thêm sau buổi báo cáo."

### Câu trả lời mẫu khi bị hỏi khó

"Đây là một vấn đề hay. Trong project này em chưa implement, nhưng em biết có thể giải quyết bằng [đưa ra hướng giải quyết]."

---

**Chúc em báo cáo thành công!** 🎉
