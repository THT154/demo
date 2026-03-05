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
from sqlalchemy import (Column, Integer, String, DateTime, Boolean, ForeignKey, 
                        create_engine, Text)
from sqlalchemy.orm import sessionmaker, relationship, declarative_base, Session
from sqlalchemy.exc import IntegrityError

# Load environment variables
load_dotenv()

# ----------------- CONFIG -----------------
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:@localhost:3306/room_booking")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# ----------------- DB SETUP (MySQL) -----------------
engine = create_engine(
    DATABASE_URL, 
    echo=False, 
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

# ----------------- PASSWORD / JWT -----------------
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

def get_password_hash(pw: str) -> str:
    return pwd_ctx.hash(pw)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_ctx.verify(plain, hashed)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# ----------------- MODELS (ORM) -----------------
class Account(Base):
    __tablename__ = "account"
    account_id = Column(Integer, primary_key=True, index=True)
    username = Column(String(128), unique=True, nullable=False, index=True)
    email = Column(String(256), unique=True, nullable=True)
    password = Column(String(256), nullable=False)
    role = Column(String(32), default="user")
    fullname = Column(String(256), nullable=True)
    gender = Column(String(16), nullable=True)
    date_of_birth = Column(DateTime, nullable=True)
    phone = Column(String(32), nullable=True)
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    bookings = relationship("RoomBooking", back_populates="account", foreign_keys="RoomBooking.student_id")

class Room(Base):
    __tablename__ = "room"
    room_id = Column(Integer, primary_key=True, index=True)
    room_code = Column(String(64), unique=True, nullable=False)
    room_name = Column(String(256), nullable=False)
    capacity = Column(Integer, default=0)
    building = Column(String(128), nullable=True)
    floor = Column(String(64), nullable=True)
    equipment = Column(Text, nullable=True)
    create_by_admin = Column(Integer, nullable=True)
    status = Column(String(32), default="active")
    is_deleted = Column(Boolean, default=False)
    
    bookings = relationship("RoomBooking", back_populates="room")

class RoomBooking(Base):
    __tablename__ = "room_booking"
    booking_id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("room.room_id"), nullable=False)
    teacher_id = Column(Integer, nullable=True)
    student_id = Column(Integer, ForeignKey("account.account_id"), nullable=True)
    booking_date = Column(DateTime, default=datetime.utcnow)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    note = Column(Text, nullable=True)
    approved_by = Column(Integer, nullable=True)
    approval_time = Column(DateTime, nullable=True)
    status = Column(String(32), default="pending")
    is_deleted = Column(Boolean, default=False)
    
    room = relationship("Room", back_populates="bookings")
    account = relationship("Account", back_populates="bookings", foreign_keys=[student_id])

Base.metadata.create_all(bind=engine)

# ----------------- Pydantic Schemas -----------------
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=6)
    email: Optional[str] = None
    fullname: Optional[str] = None

class RoomOut(BaseModel):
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
    room_id: int
    start_time: datetime
    end_time: datetime
    note: Optional[str] = None
    
    @validator("end_time")
    def end_after_start(cls, v, values):
        if "start_time" in values and v <= values["start_time"]:
            raise ValueError("end_time must be after start_time")
        return v

class ApproveRequest(BaseModel):
    booking_id: int
    action: str = Field(..., pattern="^(approve|reject)$")
    note: Optional[str] = None

# ----------------- HELPERS -----------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> Account:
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
    start = datetime.utcnow()
    response = await call_next(request)
    duration = (datetime.utcnow() - start).total_seconds()
    print(f"{start.isoformat()} - {request.method} {request.url.path} - {response.status_code} - {duration:.3f}s")
    return response

# ----------------- ROUTES -----------------
@app.get("/")
def root():
    return {"message": "Room Booking API", "docs": "/docs", "login": "/static/login.html"}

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

@app.post("/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(Account).filter(
        Account.username == form_data.username, 
        Account.is_deleted == False
    ).first()
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    token = create_access_token({"sub": user.username})
    return {"access_token": token}

@app.get("/rooms", response_model=List[RoomOut])
def get_rooms(db: Session = Depends(get_db), only_active: bool = True):
    q = db.query(Room).filter(Room.is_deleted == False)
    if only_active:
        q = q.filter(Room.status == "active")
    rooms = q.all()
    return rooms

@app.post("/bookings", status_code=201)
def create_booking(
    booking: BookingCreate, 
    user: Account = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    room = db.query(Room).filter(
        Room.room_id == booking.room_id, 
        Room.is_deleted == False
    ).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    conflict = db.query(RoomBooking).filter(
        RoomBooking.room_id == booking.room_id,
        RoomBooking.is_deleted == False,
        RoomBooking.status.in_(["pending", "approved"]),
        RoomBooking.start_time < booking.end_time,
        RoomBooking.end_time > booking.start_time
    ).first()
    if conflict:
        raise HTTPException(status_code=409, detail="Time slot already booked")
    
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
        conflict = db.query(RoomBooking).filter(
            RoomBooking.room_id == booking.room_id,
            RoomBooking.is_deleted == False,
            RoomBooking.status == "approved",
            RoomBooking.booking_id != booking.booking_id,
            RoomBooking.start_time < booking.end_time,
            RoomBooking.end_time > booking.start_time
        ).first()
        if conflict:
            raise HTTPException(status_code=409, detail="Cannot approve — conflicting approved booking exists")
        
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

@app.post("/_create_sample_admin")
def create_sample_admin(db: Session = Depends(get_db)):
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
