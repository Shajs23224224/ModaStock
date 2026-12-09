"""Administrative catalog and account management; all writes are role checked."""
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth import require_roles
from app.audit import record_event
from app.db_session import get_db
from app.demo_workspace import inventory_db
from app.models import Brand, Category, Color, Size, Product, ProductVariant, InventoryMovement, InventoryBalance, Role, User
from app.schemas import ProductCreate, ProductRead, VariantRead, UserRead
from app.security import hash_password

router = APIRouter(prefix="/admin", tags=["Administración"])
catalog_role = require_roles("ADMIN", "MANAGER")
admin_role = require_roles("ADMIN")
MasterKind = Literal["categories", "brands", "sizes", "colors"]
RoleName = Literal["ADMIN", "MANAGER", "STAFF"]
MASTERS = {"categories": Category, "brands": Brand, "sizes": Size, "colors": Color}

class MasterWrite(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(None, max_length=1000)
    hex_code: str | None = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")
    sort_order: int = Field(0, ge=0)
    is_active: bool = True

class MasterRead(MasterWrite):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID

class ProductWrite(ProductCreate):
    is_active: bool = True

class VariantWrite(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    size_id: uuid.UUID
    color_id: uuid.UUID
    sku: str = Field(min_length=1, max_length=100)
    barcode: str | None = Field(None, max_length=64)
    is_active: bool = True

class UserWrite(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    role: RoleName
    is_active: bool = True

class UserCreate(UserWrite):
    model_config = ConfigDict(str_strip_whitespace=False)
    password: str = Field(min_length=12, max_length=128)

def commit(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Datos duplicados o relacionados con otros registros") from None

def required(db, model, identifier):
    item = db.get(model, identifier)
    if not item:
        raise HTTPException(404, "Registro no encontrado")
    return item

def catalog_refs(db, payload, item=None):
    for model, attr in ((Category, "category_id"), (Brand, "brand_id")):
        identifier = getattr(payload, attr)
        if identifier and (not item or identifier != getattr(item, attr)):
            if not required(db, model, identifier).is_active:
                raise HTTPException(422, "Categoría o marca inactiva")

def master_values(kind, payload):
    maxlen = 30 if kind == "sizes" else 60 if kind == "colors" else 100
    if len(payload.name) > maxlen:
        raise HTTPException(422, f"Nombre demasiado largo (máximo {maxlen})")
    fields = {"categories": {"description"}, "brands": {"description"}, "sizes": {"sort_order"}, "colors": {"hex_code"}}
    return payload.model_dump(include={"name", "is_active"} | fields[kind])

@router.get("/masters/{kind}", response_model=list[MasterRead])
def list_masters(kind: MasterKind, db: Session = Depends(inventory_db), user: User = Depends(catalog_role)):
    model = MASTERS[kind]
    return db.scalars(select(model).order_by(model.name)).all()

@router.post("/masters/{kind}", response_model=MasterRead, status_code=201)
def create_master(kind: MasterKind, payload: MasterWrite, db: Session = Depends(inventory_db), user: User = Depends(catalog_role)):
    item = MASTERS[kind](**master_values(kind, payload))
    db.add(item)
    record_event(db, user, "CREATE", kind, item, {"active": item.is_active})
    commit(db)
    db.refresh(item)
    return item

@router.put("/masters/{kind}/{identifier}", response_model=MasterRead)
def update_master(kind: MasterKind, identifier: uuid.UUID, payload: MasterWrite, db: Session = Depends(inventory_db), user: User = Depends(catalog_role)):
    item = required(db, MASTERS[kind], identifier)
    if not payload.is_active and kind in ("sizes", "colors"):
        col = ProductVariant.size_id if kind == "sizes" else ProductVariant.color_id
        if db.scalar(select(ProductVariant.id).where(col == identifier, ProductVariant.is_active.is_(True)).limit(1)):
            raise HTTPException(409, "Desactiva primero las variantes que utilizan este valor")
    for k, v in master_values(kind, payload).items():
        setattr(item, k, v)
    record_event(db, user, "UPDATE", kind, item, {"active": item.is_active})
    commit(db)
    db.refresh(item)
    return item

@router.get("/products", response_model=list[ProductRead])
def products(q: str = Query("", max_length=100), status: Literal["all", "active", "inactive"] = "all", category_id: uuid.UUID | None = None, brand_id: uuid.UUID | None = None, offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), db: Session = Depends(inventory_db), user: User = Depends(catalog_role)):
    stmt = select(Product)
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(term), Product.model_reference.ilike(term)))
    if status != "all":
        stmt = stmt.where(Product.is_active.is_(status == "active"))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if brand_id:
        stmt = stmt.where(Product.brand_id == brand_id)
    return db.scalars(stmt.order_by(Product.name, Product.id).offset(offset).limit(limit)).all()

@router.put("/products/{identifier}", response_model=ProductRead)
def update_product(identifier: uuid.UUID, payload: ProductWrite, db: Session = Depends(inventory_db), user: User = Depends(catalog_role)):
    item = db.scalar(select(Product).where(Product.id == identifier).with_for_update())
    if not item:
        raise HTTPException(404, "Producto no encontrado")
    catalog_refs(db, payload, item)
    if not payload.is_active and db.scalar(select(InventoryBalance.id).join(ProductVariant, ProductVariant.id == InventoryBalance.variant_id).where(ProductVariant.product_id == identifier, InventoryBalance.quantity > 0).limit(1)):
        raise HTTPException(409, "El producto tiene existencias; regulariza su saldo antes de desactivarlo")
    for k, v in payload.model_dump().items():
        setattr(item, k, v)
    record_event(db, user, "UPDATE", "product", item, {"active": item.is_active})
    commit(db)
    db.refresh(item)
    return item

@router.get("/products/{identifier}/variants", response_model=list[VariantRead])
def variants(identifier: uuid.UUID, db: Session = Depends(inventory_db), user: User = Depends(catalog_role)):
    required(db, Product, identifier)
    return db.scalars(select(ProductVariant).where(ProductVariant.product_id == identifier).order_by(ProductVariant.sku)).all()

@router.put("/variants/{identifier}", response_model=VariantRead)
def update_variant(identifier: uuid.UUID, payload: VariantWrite, db: Session = Depends(inventory_db), user: User = Depends(catalog_role)):
    item = db.scalar(select(ProductVariant).where(ProductVariant.id == identifier).with_for_update())
    if not item:
        raise HTTPException(404, "Variante no encontrada")
    product = db.scalar(select(Product).where(Product.id == item.product_id).with_for_update())
    if not payload.is_active and db.scalar(select(InventoryBalance.quantity).where(InventoryBalance.variant_id == identifier)):
        raise HTTPException(409, "La variante tiene existencias; regulariza su saldo antes de desactivarla")
    required(db, Size, payload.size_id)
    required(db, Color, payload.color_id)
    if payload.is_active and (not product.is_active or not required(db, Size, payload.size_id).is_active or not required(db, Color, payload.color_id).is_active):
        raise HTTPException(422, "Producto, talla o color inactivo")
    if (payload.size_id, payload.color_id, payload.sku) != (item.size_id, item.color_id, item.sku):
        if db.scalar(select(InventoryMovement.id).where(InventoryMovement.variant_id == identifier).limit(1)) or db.scalar(select(InventoryBalance.quantity).where(InventoryBalance.variant_id == identifier)):
            raise HTTPException(409, "No se puede cambiar la identidad de una variante con historial o existencias")
    for k, v in payload.model_dump().items():
        setattr(item, k, v)
    record_event(db, user, "UPDATE", "variant", item, {"active": item.is_active})
    commit(db)
    db.refresh(item)
    return item

def user_read(db, item):
    return UserRead(id=item.id, email=item.email, full_name=item.full_name, role=required(db, Role, item.role_id).name, is_active=item.is_active)

def role_id(db, name):
    role = db.scalar(select(Role).where(Role.name == name))
    if not role:
        raise HTTPException(422, "Rol no inicializado")
    return role.id

@router.get("/roles")
def roles(db: Session = Depends(get_db), actor: User = Depends(admin_role)):
    return [{"name": r.name, "description": r.description} for r in db.scalars(select(Role).order_by(Role.name)).all() if r.name in ("ADMIN", "MANAGER", "STAFF")]

@router.get("/users", response_model=list[UserRead])
def users(q: str = Query("", max_length=100), offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db), actor: User = Depends(admin_role)):
    stmt = select(User)
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.full_name.ilike(term), User.email.ilike(term)))
    return [user_read(db, u) for u in db.scalars(stmt.order_by(User.email, User.id).offset(offset).limit(limit)).all()]

@router.post("/users", response_model=UserRead, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db), actor: User = Depends(admin_role)):
    item = User(email=str(payload.email).lower(), full_name=payload.full_name, role_id=role_id(db, payload.role), is_active=payload.is_active, password_hash=hash_password(payload.password))
    db.add(item)
    record_event(db, actor, "CREATE", "user", item, {"active": item.is_active, "role": payload.role})
    commit(db)
    db.refresh(item)
    return user_read(db, item)

@router.put("/users/{identifier}", response_model=UserRead)
def update_user(identifier: uuid.UUID, payload: UserWrite, db: Session = Depends(get_db), actor: User = Depends(admin_role)):
    if identifier == actor.id and (not payload.is_active or payload.role != "ADMIN"):
        raise HTTPException(409, "No puedes desactivar tu propia cuenta ni retirar tu propio rol ADMIN")
    item = required(db, User, identifier)
    item.email = str(payload.email).lower()
    item.full_name = payload.full_name
    item.role_id = role_id(db, payload.role)
    item.is_active = payload.is_active
    record_event(db, actor, "UPDATE", "user", item, {"active": item.is_active, "role": payload.role})
    commit(db)
    db.refresh(item)
    return user_read(db, item)
