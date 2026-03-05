"""
Database Models - Room Booking System
Phần này do nhóm Database làm
Sinh viên: [Tên sinh viên khác]
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, create_engine
from sqlalchemy.orm import sessionmaker, relationship, declarative_base
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:@localhost:3306/room_booking")

# Database setup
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

# ----------------- MODELS (ORM) -----------------

class Account(Base):
    """Model cho bảng account"""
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
    """Model cho bảng room"""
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
    """Model cho bảng room_booking"""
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

# Tạo tables
Base.metadata.create_all(bind=engine)
