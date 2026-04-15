import datetime
from typing import Optional, List 
from pydantic import BaseModel, field_validator,EmailStr

class RegisterRequest(BaseModel):
    name:     str
    email:    EmailStr
    password: str
 
    @field_validator("password")
    @classmethod
    def password_length(cls, v):
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v
 
 
class LoginRequest(BaseModel):
    email:    EmailStr
    password: str
 
 
class TokenResponse(BaseModel):
    access_token:  str
    refresh_token: str
    token_type:    str = "bearer"
    expires_in:    int              # seconds until access token expires
 
 
class RefreshRequest(BaseModel):
    refresh_token: str
 
 
class UserOut(BaseModel):
    user_id:    int
    name:       str
    email:      EmailStr
    created_at: Optional[datetime.datetime]
 
    model_config = {"from_attributes": True}
 
 
class AuthResponse(BaseModel):
    user:   UserOut
    tokens: TokenResponse
 
 
# ══════════════════════════════════════════════════════════════
#  FUNCTION
# ══════════════════════════════════════════════════════════════
 
class FunctionCreate(BaseModel):
    function_type: str
    func_date:     str           # YYYY-MM-DD
    about_func:    Optional[str] = ""
    place:         str
 
    @field_validator("func_date")
    @classmethod
    def validate_date(cls, v):
        try:
            datetime.datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be YYYY-MM-DD format")
        return v
 
 
class FunctionUpdate(BaseModel):
    function_type: Optional[str] = None
    func_date:     Optional[str] = None
    about_func:    Optional[str] = None
    place:         Optional[str] = None
    is_closed:     Optional[bool] = None
 
 
class FunctionOut(BaseModel):
    func_id:       int
    user_id:       int
    function_type: str
    func_date:     str
    about_func:    Optional[str]
    place:         str
    is_closed:     bool
    created_at:    Optional[datetime.datetime]
 
    model_config = {"from_attributes": True}
 
 
# ══════════════════════════════════════════════════════════════
#  PERSON
# ══════════════════════════════════════════════════════════════
 
class PersonCreate(BaseModel):
    name:    str
    initial: str
    city:    str
    phone:   str
 
 
class PersonUpdate(BaseModel):
    name:    Optional[str] = None
    initial: Optional[str] = None
    city:    Optional[str] = None
    phone:   Optional[str] = None
 
 
class PersonOut(BaseModel):
    person_id:  int
    user_id:    int
    name:       str
    initial:    str
    city:       str
    phone:      str
    created_at: Optional[datetime.datetime]
 
    model_config = {"from_attributes": True}
 
 
# ══════════════════════════════════════════════════════════════
#  PERSON ATTEND MY FUNCTION
# ══════════════════════════════════════════════════════════════
 
class PersonAttendCreate(BaseModel):
    func_id:      int
    person_id:    int
    amount_given: float
 
    @field_validator("amount_given")
    @classmethod
    def positive_amount(cls, v):
        if v < 0:
            raise ValueError("Amount cannot be negative")
        return v
 
 
class PersonAttendUpdate(BaseModel):
    amount_given: float
 
 
class PersonAttendOut(BaseModel):
    id:           int
    user_id:      int
    func_id:      int
    person_id:    int
    amount_given: float
    created_at:   Optional[datetime.datetime]
 
    model_config = {"from_attributes": True}
 
 
# Enriched — includes person details alongside attendance
class PersonAttendEnriched(BaseModel):
    id:           int
    func_id:      int
    person_id:    int
    amount_given: float
    created_at:   Optional[datetime.datetime]
    name:         str
    initial:      str
    city:         str
    phone:        str
 
 
# ══════════════════════════════════════════════════════════════
#  USER ATTEND PERSON FUNCTION
# ══════════════════════════════════════════════════════════════
 
class UserAttendCreate(BaseModel):
    person_id:   int
    func_name:   str
    place:       str
    func_date:   str
    amount_paid: float
    notes:       Optional[str] = ""
 
    @field_validator("amount_paid")
    @classmethod
    def positive_amount(cls, v):
        if v < 0:
            raise ValueError("Amount cannot be negative")
        return v
 
 
class UserAttendUpdate(BaseModel):
    func_name:   Optional[str]   = None
    place:       Optional[str]   = None
    func_date:   Optional[str]   = None
    amount_paid: Optional[float] = None
    notes:       Optional[str]   = None
 
 
class UserAttendOut(BaseModel):
    id:          int
    user_id:     int
    person_id:   int
    func_name:   str
    place:       str
    func_date:   str
    amount_paid: float
    notes:       Optional[str]
    created_at:  Optional[datetime.datetime]
 
    model_config = {"from_attributes": True}
 
 
# ══════════════════════════════════════════════════════════════
#  STATUS / DASHBOARD
# ══════════════════════════════════════════════════════════════
 
class PersonStatus(BaseModel):
    person_id:      int
    name:           str
    initial:        str
    city:           str
    phone:          str
    total_received: float   # sum of what person gave at user's functions
    total_paid:     float   # sum of what user paid at person's functions
    balance:        float   # received - paid (+ve = person owes user)
 
 
class DashboardOut(BaseModel):
    total_functions: int
    total_persons:   int
    total_received:  float
    total_paid:      float
    net_balance:     float
 