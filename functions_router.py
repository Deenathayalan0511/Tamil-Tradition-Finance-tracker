# app/routers/functions_router.py
# ─────────────────────────────────────────────────────────────
#  Function endpoints — user_id always from token
#
#  GET    /functions          → list user's functions
#  POST   /functions          → create function
#  GET    /functions/{id}     → get single function
#  PUT    /functions/{id}     → update function
#  DELETE /functions/{id}     → delete function
#  POST   /functions/{id}/close → close function
# ─────────────────────────────────────────────────────────────

 
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
 
from database import get_db
from auth import get_current_user
from models import User, Function
from schemas import FunctionCreate, FunctionUpdate, FunctionOut
 
router = APIRouter(prefix="/functions", tags=["Functions"])

 
def _get_function_or_404(func_id: int, user_id: int, db: Session) -> Function:
    """Fetch function that belongs to this user or raise 404."""
    fn = db.query(Function).filter(
        Function.func_id == func_id,
        Function.user_id == user_id,
    ).first()
    if not fn:
        raise HTTPException(status_code=404, detail="Function not found")
    return fn

@router.get("", response_model=List[FunctionOut])
def list_functions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    List all functions created by the logged-in user.
    user_id comes from the access token — not from the request body.
    """
    return (
        db.query(Function)
        .filter(Function.user_id == current_user.user_id)
        .order_by(Function.func_date.desc())
        .all()
    )

@router.post("", response_model=FunctionOut, status_code=201)
def create_function(
    body: FunctionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a new function.
    user_id is injected from the token — user cannot fake ownership.
    """
    fn = Function(
        user_id       = current_user.user_id,   # ← from token
        function_type = body.function_type,
        func_date     = body.func_date,
        about_func    = body.about_func,
        place         = body.place,
    )
    db.add(fn)
    db.commit()
    db.refresh(fn)
    return fn

@router.get("/{func_id}", response_model=FunctionOut)
def get_function(
    func_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_function_or_404(func_id, current_user.user_id, db)

@router.put("/{func_id}", response_model=FunctionOut)
def update_function(
    func_id: int,
    body: FunctionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fn = _get_function_or_404(func_id, current_user.user_id, db)
 
    # Only update fields that were sent (partial update)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(fn, field, value)
 
    db.commit()
    db.refresh(fn)
    return fn

@router.post("/{func_id}/close", response_model=FunctionOut)
def close_function(
    func_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a function as closed — no more attendance records can be added."""
    fn = _get_function_or_404(func_id, current_user.user_id, db)
    fn.is_closed = True
    db.commit()
    db.refresh(fn)
    return fn

@router.delete("/{func_id}", status_code=204)
def delete_function(
    func_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fn = _get_function_or_404(func_id, current_user.user_id, db)
    db.delete(fn)
    db.commit()