"""
API Routes - Room Booking System
Sinh viên: Nguyễn Đức Anh
Nhiệm vụ: Authentication, Authorization, API endpoints
"""

from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from jose import jwt, JWTError
from passlib.context import CryptContext

# Import models từ file database (do nhóm khác làm)
from database_models import Account, Room, RoomBooking, SessionLocal, Base, engine

# Load environment variables
load_dotenv()

# ----------------- CONFIG -----------------
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# ----------------- PASSWORD / JWT -----------------
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

def get_password_hash(pw: str) -> str:
    """Hash password bằng bcrypt"""
    return pwd_ctx.hash(pw)

def verify_password(plain: str, hashed: str) -> bool:
    """Verify password với hash"""
    return pwd_ctx.verify(plain, hashed)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """
    Tạo JWT access token
    
    Args:
        data: Dictionary chứa claims (thường là {"sub": username})
        expires_delta: Thời gian hết hạn (mặc định 60 phút)
    
    Returns:
        JWT token string
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# ----------------- Pydantic Schemas -----------------
class TokenResponse(BaseModel):
    """Response schema cho login endpoint"""
    access_token: str
    token_type: str = "bearer"

class RegisterRequest(BaseModel):
    """Request schema cho register endpoint"""
    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=6)
    email: Optional[str] = None
    fullname: Optional[str] = None

class RoomOut(BaseModel):
    """Response schema cho room data"""
    room_id: int
    room_code: str
    room_name: str
    capacity: int
    building: Optional[str]
    floor: Optional[str]
    equipment: Optional[str]
    status: str
    
    class Config:
        from_attributes = True

class BookingCreate(BaseModel):
    """Request schema cho tạo booking"""
    room_id: int
    start_time: datetime
    end_time: datetime
    note: Optional[str] = None
    
    @validator("end_time")
    def end_after_start(cls, v, values):
        """Validate end_time phải sau start_time"""
        if "start_time" in values and v <= values["start_time"]:
            raise ValueError("end_time must be after start_time")
        return v

class ApproveRequest(BaseModel):
    """Request schema cho approve/reject booking"""
    booking_id: int
    action: str = Field(..., pattern="^(approve|reject)$")
    note: Optional[str] = None

# ----------------- HELPERS -----------------
def get_db():
    """Dependency để lấy database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)) -> Account:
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
        detail="Could not validate credentials"
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = db.query(Account).filter(
        Account.username == username, 
        Account.is_deleted == False
    ).first()
    if not user:
        raise credentials_exception
    return user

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

# ----------------- APP & MIDDLEWARE -----------------
app = FastAPI(title="Room Booking API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.middleware("http")
async def log_middleware(request: Request, call_next):
    """
    Middleware ghi log mọi request
    
    Log format: timestamp - method path - status_code - duration
    """
    start = datetime.utcnow()
    response = await call_next(request)
    duration = (datetime.utcnow() - start).total_seconds()
    print(f"{start.isoformat()} - {request.method} {request.url.path} - {response.status_code} - {duration:.3f}s")
    return response

# ----------------- ROUTES -----------------

@app.get("/")
def root():
    """Root endpoint - API info"""
    return {
        "message": "Room Booking API", 
        "docs": "/docs", 
        "login": "/static/login.html"
    }

# ========== AUTHENTICATION APIs ==========

@app.post("/register", status_code=201)
def register(payload: RegisterRequest, db = Depends(get_db)):
    """
    Đăng ký tài khoản mới
    
    Args:
        payload: Thông tin đăng ký (username, password, email, fullname)
        db: Database session
    
    Returns:
        {"message": "User created", "user_id": int}
    
    Raises:
        HTTPException 409: Username hoặc email đã tồn tại
    """
    from sqlalchemy.exc import IntegrityError
    
    # Hash password
    hashed = get_password_hash(payload.password)
    
    # Tạo user mới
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

@app.post("/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db = Depends(get_db)):
    """
    Đăng nhập và nhận JWT token
    
    Args:
        form_data: Form data với username và password
        db: Database session
    
    Returns:
        {"access_token": str, "token_type": "bearer"}
    
    Raises:
        HTTPException 400: Sai username hoặc password
    """
    # Tìm user
    user = db.query(Account).filter(
        Account.username == form_data.username, 
        Account.is_deleted == False
    ).first()
    
    # Verify password
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=400, 
            detail="Incorrect username or password"
        )
    
    # Tạo token
    access_token = create_access_token(data={"sub": user.username})
    
    return {"access_token": access_token}

# ========== ROOM APIs ==========

@app.get("/rooms", response_model=List[RoomOut])
def get_rooms(db = Depends(get_db), only_active: bool = True):
    """
    Lấy danh sách phòng
    
    Args:
        db: Database session
        only_active: Chỉ lấy phòng active (default: True)
    
    Returns:
        List[RoomOut]: Danh sách phòng
    """
    q = db.query(Room).filter(Room.is_deleted == False)
    if only_active:
        q = q.filter(Room.status == "active")
    rooms = q.all()
    return rooms

# ========== BOOKING APIs ==========

@app.post("/bookings", status_code=201)
def create_booking(
    booking: BookingCreate,
    user: Account = Depends(get_current_user),
    db = Depends(get_db)
):
    """
    Tạo booking mới (yêu cầu authentication)
    
    Args:
        booking: Thông tin booking (room_id, start_time, end_time, note)
        user: User hiện tại (từ token)
        db: Database session
    
    Returns:
        {"message": "Booking created", "booking_id": int}
    
    Raises:
        HTTPException 404: Phòng không tồn tại
        HTTPException 409: Trùng lịch với booking khác
    """
    # Kiểm tra phòng tồn tại
    room = db.query(Room).filter(
        Room.room_id == booking.room_id, 
        Room.is_deleted == False
    ).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Kiểm tra conflict (trùng lịch)
    conflict = db.query(RoomBooking).filter(
        RoomBooking.room_id == booking.room_id,
        RoomBooking.is_deleted == False,
        RoomBooking.status.in_(["pending", "approved"]),
        RoomBooking.start_time < booking.end_time,
        RoomBooking.end_time > booking.start_time
    ).first()
    
    if conflict:
        raise HTTPException(status_code=409, detail="Time slot already booked")
    
    # Tạo booking mới
    new_booking = RoomBooking(
        room_id=booking.room_id,
        student_id=user.account_id,
        start_time=booking.start_time,
        end_time=booking.end_time,
        note=booking.note,
        status="pending",
        booking_date=datetime.utcnow()
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    
    return {"message": "Booking created", "booking_id": new_booking.booking_id}

# ========== ADMIN APIs ==========

@app.post("/approve")
def approve_booking(
    payload: ApproveRequest, 
    admin: Account = Depends(require_role("admin")), 
    db = Depends(get_db)
):
    """
    Duyệt hoặc từ chối booking (chỉ admin)
    
    Args:
        payload: Thông tin approve (booking_id, action, note)
        admin: Admin user (từ token)
        db: Database session
    
    Returns:
        {"message": "Booking approved/rejected", "booking_id": int}
    
    Raises:
        HTTPException 404: Booking không tồn tại
        HTTPException 409: Không thể approve do conflict
    """
    # Tìm booking
    booking = db.query(RoomBooking).filter(
        RoomBooking.booking_id == payload.booking_id, 
        RoomBooking.is_deleted == False
    ).first()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if payload.action == "approve":
        # Double-check conflict trước khi approve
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
        booking.note = (booking.note or "") + f"\n[Approved note] {payload.note or ''}"
    else:
        booking.status = "rejected"
        booking.approved_by = admin.account_id
        booking.approval_time = datetime.utcnow()
        booking.note = (booking.note or "") + f"\n[Rejected note] {payload.note or ''}"
    
    db.add(booking)
    db.commit()
    
    return {"message": f"Booking {payload.action}d", "booking_id": booking.booking_id}

# ========== HELPER ENDPOINT ==========

@app.post("/_create_sample_admin")
def create_sample_admin(db = Depends(get_db)):
    """
    Helper endpoint để tạo admin mẫu (chỉ dùng lần đầu)
    
    Returns:
        {"message": "created admin", "username": "admin", "password": "admin123"}
    """
    if db.query(Account).filter(Account.username == "admin").first():
        return {"message": "admin exists"}
    
    admin = Account(
        username="admin", 
        password=get_password_hash("admin123"), 
        role="admin", 
        fullname="Site Admin"
    )
    db.add(admin)
    db.commit()
    
    return {"message": "created admin", "username": "admin", "password": "admin123"}
