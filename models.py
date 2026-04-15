from sqlalchemy import(
    create_engine, Column, Integer, String, Float,
    Date, Text, DateTime,ForeignKey
)
from database import Base
import  datetime
from sqlalchemy.orm import  relationship

class User(Base):
    """Login user. Everything belongs to this user only."""
    __tablename__ = "users"
 
    user_id       = Column(Integer, primary_key=True, autoincrement=True)
    name          = Column(String(100), nullable=False)
    email        = Column(String(50),  nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at    = Column(DateTime, default=datetime.datetime.utcnow)
 
    # relationships
    functions          = relationship("Function",           back_populates="user", cascade="all, delete")
    persons            = relationship("Person",             back_populates="user", cascade="all, delete")
    attend_records     = relationship("PersonAttendMyFunc", back_populates="user", cascade="all, delete")
    my_attend_records  = relationship("UserAttendPersonFunc", back_populates="user", cascade="all, delete")
 
class RefreshToken(Base):
    """
    Stored refresh tokens. On logout or rotation, old tokens are revoked.
    One user can have multiple active sessions (multiple devices).
    """
    __tablename__ = "refresh_tokens"
 
    id         = Column(Integer, primary_key=True, autoincrement=True)
    user_id    = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    token      = Column(Text, nullable=False, unique=True)
    is_revoked = Column(Boolean, default=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
 
    user = relationship("User", back_populates="refresh_tokens")

    
class Function(Base):
    """Functions hosted by the logged-in user."""
    __tablename__ = "functions"
 
    func_id       = Column(Integer, primary_key=True, autoincrement=True)
    user_id       = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    function_type = Column(String(100), nullable=False)   # Wedding, Birthday, etc.
    func_date     = Column(String(20),  nullable=False)   # YYYY-MM-DD
    about_func    = Column(Text, default="")
    place         = Column(String(200), nullable=False)
    created_at    = Column(DateTime, default=datetime.datetime.utcnow)
 
    user           = relationship("User",                back_populates="functions")
    attend_records = relationship("PersonAttendMyFunc",  back_populates="function", cascade="all, delete")


class Person(Base):
    """
    People tracked by the user.
    A person belongs ONLY to one user — not shared.
    No unique constraint — same name/initial/city is allowed.
    Use name + initial + city + phone together to identify the same person.
    """
    __tablename__ = "persons"
 
    person_id  = Column(Integer, primary_key=True, autoincrement=True)
    user_id    = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    name       = Column(String(100), nullable=False)
    initial    = Column(String(20),  nullable=False)
    city       = Column(String(100), nullable=False)
    phone      = Column(String(20),  nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
 
    user              = relationship("User",               back_populates="persons")
    attend_records    = relationship("PersonAttendMyFunc", back_populates="person", cascade="all, delete")
    user_went_to      = relationship("UserAttendPersonFunc", back_populates="person", cascade="all, delete")
 
 
class PersonAttendMyFunc(Base):
    """
    Tracks: which PERSON attended which of MY functions and gave how much.
    A person can attend ALL, ONE, or NONE of user's functions.
    No unique constraint — same person can have multiple records per function (e.g. corrections).
    """
    __tablename__ = "person_attend_my_func"
 
    id           = Column(Integer, primary_key=True, autoincrement=True)
    user_id      = Column(Integer, ForeignKey("users.user_id",      ondelete="CASCADE"), nullable=False, index=True)
    func_id      = Column(Integer, ForeignKey("functions.func_id",  ondelete="CASCADE"), nullable=False)
    person_id    = Column(Integer, ForeignKey("persons.person_id",  ondelete="CASCADE"), nullable=False)
    amount_given = Column(Float,   nullable=False, default=0.0)
    created_at   = Column(DateTime, default=datetime.datetime.utcnow)
 
    user     = relationship("User",     back_populates="attend_records")
    function = relationship("Function", back_populates="attend_records")
    person   = relationship("Person",   back_populates="attend_records")


class UserAttendPersonFunc(Base):
    """
    Tracks: which PERSON's function did the USER attend, and how much did the user pay.
    The function here is the person's function (not stored in our Function table).
    We store the details directly (func_name, place, date).
    """
    __tablename__ = "user_attend_person_func"
 
    id          = Column(Integer, primary_key=True, autoincrement=True)
    user_id     = Column(Integer, ForeignKey("users.user_id",     ondelete="CASCADE"), nullable=False, index=True)
    person_id   = Column(Integer, ForeignKey("persons.person_id", ondelete="CASCADE"), nullable=False)
    func_name   = Column(String(200), nullable=False)   # person's function name/type
    place       = Column(String(200), nullable=False)
    func_date   = Column(String(20),  nullable=False)   # YYYY-MM-DD
    amount_paid = Column(Float, nullable=False, default=0.0)  # what user paid at this function
    notes       = Column(Text, default="")
    created_at  = Column(DateTime, default=datetime.datetime.utcnow)
 
    user   = relationship("User",   back_populates="my_attend_records")
    person = relationship("Person", back_populates="user_went_to")