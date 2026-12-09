"""Supplier management and administrative audit history."""
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session
from app.auth import require_roles, get_current_user
from app.demo_workspace import inventory_db
from app.models import Supplier, AuditEvent, User
from app.audit import record_event
from app.administration import commit

router = APIRouter(tags=["Gestión empresarial"])
manager = require_roles("ADMIN", "MANAGER")
administrator = require_roles("ADMIN")

class SupplierWrite(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=150)
    contact_name: str | None = Field(None, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=40)
    is_active: bool = True

class SupplierRead(SupplierWrite):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID

class SupplierOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str

def filter_suppliers(q, status):
    stmt = select(Supplier)
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Supplier.name.ilike(term), Supplier.contact_name.ilike(term)))
    if status != "all":
        stmt = stmt.where(Supplier.is_active.is_(status == "active"))
    return stmt

@router.get("/suppliers/options", response_model=list[SupplierOption])
def supplier_options(q: str = Query("", max_length=100), include_inactive: bool = False,
                     limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                     db: Session = Depends(inventory_db), _actor: User = Depends(get_current_user)):
    stmt = select(Supplier)
    if q.strip():
        stmt = stmt.where(Supplier.name.ilike(f"%{q.strip()}%"))
    if not include_inactive:
        stmt = stmt.where(Supplier.is_active.is_(True))
    return db.scalars(stmt.order_by(Supplier.name, Supplier.id).offset(offset).limit(limit)).all()

@router.get("/suppliers")
def suppliers(q: str = Query("", max_length=100), status: Literal["all","active","inactive"] = "all",
              offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
              db: Session = Depends(inventory_db), actor: User = Depends(manager)):
    stmt = filter_suppliers(q, status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Supplier.name, Supplier.id).offset(offset).limit(limit)).all()
    return {"total": total, "rows": [SupplierRead.model_validate(item) for item in items]}

@router.post("/suppliers", response_model=SupplierRead, status_code=201)
def create_supplier(payload: SupplierWrite, db: Session = Depends(inventory_db), actor: User = Depends(manager)):
    item = Supplier(**payload.model_dump())
    db.add(item)
    record_event(db, actor, "CREATE", "supplier", item, {"active": item.is_active})
    commit(db)
    db.refresh(item)
    return item

@router.put("/suppliers/{identifier}", response_model=SupplierRead)
def update_supplier(identifier: uuid.UUID, payload: SupplierWrite, db: Session = Depends(inventory_db), actor: User = Depends(manager)):
    item = db.scalar(select(Supplier).where(Supplier.id == identifier).with_for_update())
    if not item:
        raise HTTPException(404, "Proveedor no encontrado")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    record_event(db, actor, "UPDATE", "supplier", item, {"active": item.is_active})
    commit(db)
    db.refresh(item)
    return item

@router.get("/admin/audit-events")
def audit_events(q: str = Query("", max_length=100), action: str | None = Query(None, max_length=80),
                 offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
                 db: Session = Depends(inventory_db), actor: User = Depends(administrator)):
    stmt = select(AuditEvent, User.full_name).outerjoin(User, User.id == AuditEvent.user_id)
    if action:
        stmt = stmt.where(AuditEvent.action == action)
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(AuditEvent.entity_type.ilike(term), User.full_name.ilike(term)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.execute(stmt.order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc()).offset(offset).limit(limit)).all()
    return {"total": total, "rows": [
        {"id": item.id, "user_id": item.user_id, "user_name": name, "action": item.action,
         "entity_type": item.entity_type, "entity_id": item.entity_id, "details": item.details,
         "created_at": item.created_at} for item, name in rows]}
