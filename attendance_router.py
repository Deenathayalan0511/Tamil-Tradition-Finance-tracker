# app/routers/attendance_router.py
# ─────────────────────────────────────────────────────────────
#  Two attendance flows — user_id always from token
#
#  FLOW A: Person attends MY function
#    POST   /attendance/my-function          → record person gave amount
#    GET    /attendance/my-function/{func_id}→ list all persons for a function
#    PUT    /attendance/my-function/{id}     → update amount
#    DELETE /attendance/my-function/{id}     → delete record
#
#  FLOW B: User attends PERSON's function
#    POST   /attendance/person-function      → record user paid amount
#    GET    /attendance/person-function      → list all records
#    GET    /attendance/person-function/{person_id} → records for one person
#    PUT    /attendance/person-function/{id} → update record
#    DELETE /attendance/person-function/{id} → delete record
# ─────────────────────────────────────────────────────────────
 
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
 
from database import get_db
from auth import get_current_user
from models import (
    User, Function, Person,
    PersonAttendMyFunc, UserAttendPersonFunc
)
from schemas import (
    PersonAttendCreate, PersonAttendUpdate,
    PersonAttendOut, PersonAttendEnriched,
    UserAttendCreate, UserAttendUpdate, UserAttendOut,
)
 
router = APIRouter(prefix="/attendance", tags=["Attendance"])


# ══════════════════════════════════════════════════════════════
#  FLOW A — Person attends MY function
# ══════════════════════════════════════════════════════════════
 
@router.post("/my-function", response_model=PersonAttendOut, status_code=201)
def record_person_at_my_func(
    body: PersonAttendCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Record that a person attended one of the user's functions and gave an amount.
 
    user_id is from the token — the user cannot assign records to other users.
    Validates:
      - function belongs to this user
      - person belongs to this user
      - function is not closed
    """
    # Verify function belongs to this user
    fn = db.query(Function).filter(
        Function.func_id == body.func_id,
        Function.user_id == current_user.user_id,
    ).first()
    if not fn:
        raise HTTPException(404, "Function not found")
    if fn.is_closed:
        raise HTTPException(400, "Cannot add records to a closed function")
 
    # Verify person belongs to this user
    person = db.query(Person).filter(
        Person.person_id == body.person_id,
        Person.user_id   == current_user.user_id,
    ).first()
    if not person:
        raise HTTPException(404, "Person not found")
 
    record = PersonAttendMyFunc(
        user_id      = current_user.user_id,   # ← from token
        func_id      = body.func_id,
        person_id    = body.person_id,
        amount_given = body.amount_given,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record



@router.get("/my-function/{func_id}", response_model=List[PersonAttendEnriched])
def list_persons_at_my_func(
    func_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    List all persons who attended a specific function, with their details.
    user_id from token ensures you only see your own function's records.
    """
    # Check function belongs to user
    fn = db.query(Function).filter(
        Function.func_id == func_id,
        Function.user_id == current_user.user_id,
    ).first()
    if not fn:
        raise HTTPException(404, "Function not found")
 
    records = (
        db.query(PersonAttendMyFunc)
        .filter(
            PersonAttendMyFunc.func_id  == func_id,
            PersonAttendMyFunc.user_id  == current_user.user_id,
        )
        .all()
    )
 
    # Enrich with person details
    enriched = []
    for r in records:
        p = db.query(Person).filter(Person.person_id == r.person_id).first()
        enriched.append(PersonAttendEnriched(
            id           = r.id,
            func_id      = r.func_id,
            person_id    = r.person_id,
            amount_given = r.amount_given,
            created_at   = r.created_at,
            name         = p.name    if p else "Unknown",
            initial      = p.initial if p else "",
            city         = p.city    if p else "",
            phone        = p.phone   if p else "",
        ))
    return enriched

@router.put("/my-function/{record_id}", response_model=PersonAttendOut)
def update_person_attendance(
    record_id: int,
    body: PersonAttendUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the amount for a specific attendance record."""
    rec = db.query(PersonAttendMyFunc).filter(
        PersonAttendMyFunc.id      == record_id,
        PersonAttendMyFunc.user_id == current_user.user_id,
    ).first()
    if not rec:
        raise HTTPException(404, "Attendance record not found")
 
    rec.amount_given = body.amount_given
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/my-function/{record_id}", status_code=204)
def delete_person_attendance(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(PersonAttendMyFunc).filter(
        PersonAttendMyFunc.id      == record_id,
        PersonAttendMyFunc.user_id == current_user.user_id,
    ).first()
    if not rec:
        raise HTTPException(404, "Record not found")
    db.delete(rec)
    db.commit()


# ══════════════════════════════════════════════════════════════
#  FLOW B — User attends PERSON's function
# ══════════════════════════════════════════════════════════════
 
@router.post("/person-function", response_model=UserAttendOut, status_code=201)
def record_user_at_person_func(
    body: UserAttendCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Record that the user attended a person's function and paid an amount.
    The function is the person's event — stored as func_name/place/date directly.
    user_id from token.
    """
    # Verify person belongs to this user
    person = db.query(Person).filter(
        Person.person_id == body.person_id,
        Person.user_id   == current_user.user_id,
    ).first()
    if not person:
        raise HTTPException(404, "Person not found")
 
    record = UserAttendPersonFunc(
        user_id     = current_user.user_id,   # ← from token
        person_id   = body.person_id,
        func_name   = body.func_name,
        place       = body.place,
        func_date   = body.func_date,
        amount_paid = body.amount_paid,
        notes       = body.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@router.get("/person-function", response_model=List[UserAttendOut])
def list_user_attend_all(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """All functions the user has attended across all persons."""
    return (
        db.query(UserAttendPersonFunc)
        .filter(UserAttendPersonFunc.user_id == current_user.user_id)
        .order_by(UserAttendPersonFunc.func_date.desc())
        .all()
    )

@router.get("/person-function/by-person/{person_id}", response_model=List[UserAttendOut])
def list_user_attend_for_person(
    person_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """All functions the user attended that belong to a specific person."""
    return (
        db.query(UserAttendPersonFunc)
        .filter(
            UserAttendPersonFunc.user_id   == current_user.user_id,
            UserAttendPersonFunc.person_id == person_id,
        )
        .all()
    )

@router.put("/person-function/{record_id}", response_model=UserAttendOut)
def update_user_attendance(
    record_id: int,
    body: UserAttendUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(UserAttendPersonFunc).filter(
        UserAttendPersonFunc.id      == record_id,
        UserAttendPersonFunc.user_id == current_user.user_id,
    ).first()
    if not rec:
        raise HTTPException(404, "Record not found")
 
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(rec, field, value)
    db.commit()
    db.refresh(rec)
    return rec



@router.delete("/person-function/{record_id}", status_code=204)
def delete_user_attendance(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(UserAttendPersonFunc).filter(
        UserAttendPersonFunc.id      == record_id,
        UserAttendPersonFunc.user_id == current_user.user_id,
    ).first()
    if not rec:
        raise HTTPException(404, "Record not found")
    db.delete(rec)
    db.commit()
