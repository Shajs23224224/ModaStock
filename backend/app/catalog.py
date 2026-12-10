import uuid
from typing import Literal
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, or_, and_, func, case
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.demo_workspace import inventory_db
from app.models import Brand, Category, Color, InventoryBalance, InventoryMovement, Product, ProductVariant, Size, User, Supplier
from app.auth import get_current_user, require_roles
from app.audit import record_event
from app.schemas import (
    ColorRead, MinimumStockUpdate, MovementHistoryRead, ProductCreate, ProductRead,
    ReconciliationRead, StockSummary,
    SizeRead, StockRead, VariantCreate, VariantInventoryRead, VariantRead,
)

router = APIRouter(tags=["Catálogo e inventario"])

@router.post("/products", response_model=ProductRead, status_code=201)
def create_product(payload: ProductCreate, db: Session = Depends(inventory_db), _user: User = Depends(require_roles("ADMIN", "MANAGER"))):
    for model, identifier in ((Category, payload.category_id), (Brand, payload.brand_id)):
        if identifier:
            item = db.get(model, identifier)
            if not item or not item.is_active:
                raise HTTPException(422, "Categoría o marca inexistente/inactiva")
    item = Product(**payload.model_dump())
    db.add(item)
    try:
        record_event(db, _user, "CREATE", "product", item, {"active": True})
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Referencia de producto duplicada") from None
    db.refresh(item)
    return item

@router.get("/products", response_model=list[ProductRead])
def list_products(order: Literal["name", "newest"] = "name", limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), q: str | None = Query(None, max_length=100), category_id: uuid.UUID | None = None, brand_id: uuid.UUID | None = None, db: Session = Depends(inventory_db), _user: User = Depends(get_current_user)):
    stmt = select(Product).where(Product.is_active.is_(True))
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(term), Product.model_reference.ilike(term)))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if brand_id:
        stmt = stmt.where(Product.brand_id == brand_id)
    ordering = (Product.created_at.desc(), Product.id.desc()) if order == "newest" else (Product.name, Product.id)
    return db.scalars(stmt.order_by(*ordering).limit(limit).offset(offset)).all()

@router.get("/products/{product_id}", response_model=ProductRead)
def get_product(product_id: uuid.UUID, db: Session = Depends(inventory_db), _user: User = Depends(get_current_user)):
    item = db.get(Product, product_id)
    if not item or not item.is_active:
        raise HTTPException(404, "Producto no encontrado")
    return item

@router.post("/products/{product_id}/variants", response_model=VariantRead, status_code=201)
def create_variant(product_id: uuid.UUID, payload: VariantCreate, db: Session = Depends(inventory_db), _user: User = Depends(require_roles("ADMIN", "MANAGER"))):
    product = db.scalar(select(Product).where(Product.id == product_id).with_for_update())
    size, color = db.get(Size, payload.size_id), db.get(Color, payload.color_id)
    if not product or not product.is_active:
        raise HTTPException(404, "Producto no encontrado")
    if not size or not size.is_active or not color or not color.is_active:
        raise HTTPException(422, "Talla o color inexistente/inactivo")
    variant = ProductVariant(product_id=product_id, **payload.model_dump(exclude={"minimum_quantity"}))
    db.add(variant)
    try:
        db.flush()
        db.add(InventoryBalance(variant_id=variant.id, quantity=0, minimum_quantity=payload.minimum_quantity))
        record_event(db, _user, "CREATE", "variant", variant, {"active": variant.is_active})
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "SKU, código de barras o combinación duplicada") from None
    db.refresh(variant)
    return variant

@router.get("/sizes", response_model=list[SizeRead])
def list_sizes(db: Session = Depends(inventory_db), _user: User = Depends(get_current_user)):
    return db.scalars(select(Size).where(Size.is_active.is_(True)).order_by(Size.sort_order, Size.name)).all()

@router.get("/colors", response_model=list[ColorRead])
def list_colors(db: Session = Depends(inventory_db), _user: User = Depends(get_current_user)):
    return db.scalars(select(Color).where(Color.is_active.is_(True)).order_by(Color.name)).all()

def _query_variants(
    db: Session,
    q: str | None,
    product_id: uuid.UUID | None,
    low_stock_only: bool,
    limit: int,
    offset: int,
    size_id: uuid.UUID | None = None,
    color_id: uuid.UUID | None = None,
    stock_status: str = "all",
):
    stmt = (
        select(ProductVariant, Product, Size, Color, InventoryBalance)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(Size, Size.id == ProductVariant.size_id)
        .join(Color, Color.id == ProductVariant.color_id)
        .join(InventoryBalance, InventoryBalance.variant_id == ProductVariant.id)
        .where(ProductVariant.is_active.is_(True), Product.is_active.is_(True), Size.is_active.is_(True), Color.is_active.is_(True))
    )
    if product_id:
        stmt = stmt.where(ProductVariant.product_id == product_id)
    if q and q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(ProductVariant.sku.ilike(term), Product.name.ilike(term), Product.model_reference.ilike(term), Size.name.ilike(term), Color.name.ilike(term)))
    if size_id:
        stmt = stmt.where(ProductVariant.size_id == size_id)
    if color_id:
        stmt = stmt.where(ProductVariant.color_id == color_id)
    low = and_(InventoryBalance.minimum_quantity > 0, InventoryBalance.quantity <= InventoryBalance.minimum_quantity)
    if low_stock_only:
        stmt = stmt.where(low)
    if stock_status == "low":
        stmt = stmt.where(low, InventoryBalance.quantity > 0)
    elif stock_status == "out":
        stmt = stmt.where(InventoryBalance.quantity == 0)
    elif stock_status == "available":
        stmt = stmt.where(InventoryBalance.quantity > 0, ~low)
    elif stock_status == "alert":
        stmt = stmt.where(or_(low, InventoryBalance.quantity == 0))
    rows = db.execute(stmt.order_by(Product.name, ProductVariant.sku).limit(limit).offset(offset)).all()
    return [
        VariantInventoryRead(
            id=v.id, product_id=p.id, product_name=p.name, model_reference=p.model_reference,
            size_id=s.id, size_name=s.name, color_id=c.id, color_name=c.name,
            sku=v.sku, barcode=v.barcode, is_active=v.is_active,
            quantity=b.quantity, minimum_quantity=b.minimum_quantity,
            low_stock=b.minimum_quantity > 0 and b.quantity <= b.minimum_quantity, out_of_stock=b.quantity == 0,
        )
        for v, p, s, c, b in rows
    ]


@router.get("/variants", response_model=list[VariantInventoryRead])
def list_variants(
    q: str | None = Query(default=None, max_length=100),
    product_id: uuid.UUID | None = None,
    low_stock_only: bool = False,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(inventory_db),
    _user: User = Depends(get_current_user),
):
    return _query_variants(db, q, product_id, low_stock_only, limit, offset)

@router.get("/variants/{variant_id}/stock", response_model=StockRead)
def get_stock(variant_id: uuid.UUID, db: Session = Depends(inventory_db), _user: User = Depends(get_current_user)):
    balance = db.scalar(select(InventoryBalance).where(InventoryBalance.variant_id == variant_id))
    if not balance:
        raise HTTPException(404, "Existencia no encontrada")
    return StockRead(variant_id=variant_id, quantity=balance.quantity, minimum_quantity=balance.minimum_quantity, low_stock=balance.minimum_quantity > 0 and balance.quantity <= balance.minimum_quantity, out_of_stock=balance.quantity == 0)

@router.patch("/variants/{variant_id}/minimum-stock", response_model=StockRead)
def update_minimum_stock(variant_id: uuid.UUID, payload: MinimumStockUpdate, db: Session = Depends(inventory_db), _user: User = Depends(require_roles("ADMIN", "MANAGER"))):
    variant = db.scalar(select(ProductVariant).where(ProductVariant.id == variant_id).with_for_update())
    if not variant or not variant.is_active:
        raise HTTPException(404, "Variante no disponible")
    product = db.scalar(select(Product).where(Product.id == variant.product_id).with_for_update())
    if not product or not product.is_active:
        raise HTTPException(409, "Producto inactivo")
    balance = db.scalar(select(InventoryBalance).where(InventoryBalance.variant_id == variant_id).with_for_update())
    if not balance:
        raise HTTPException(404, "Existencia no encontrada")
    previous = balance.minimum_quantity
    balance.minimum_quantity = payload.minimum_quantity
    if previous != payload.minimum_quantity:
        balance.updated_at = datetime.now(timezone.utc)
    record_event(db, _user, "SET_MINIMUM", "variant", variant, {"before": previous, "after": payload.minimum_quantity})
    db.commit()
    db.refresh(balance)
    return StockRead(variant_id=variant_id, quantity=balance.quantity, minimum_quantity=balance.minimum_quantity, low_stock=balance.minimum_quantity > 0 and balance.quantity <= balance.minimum_quantity, out_of_stock=balance.quantity == 0)

@router.get("/inventory/stock", response_model=list[VariantInventoryRead])
def list_stock(
    low_stock_only: bool = False,
    product_id: uuid.UUID | None = None,
    size_id: uuid.UUID | None = None,
    color_id: uuid.UUID | None = None,
    stock_status: Literal["all", "available", "low", "out", "alert"] = "all",
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(inventory_db),
    _user: User = Depends(get_current_user),
):
    return _query_variants(db, q, product_id, low_stock_only, limit, offset, size_id, color_id, stock_status)

@router.get("/inventory/movements", response_model=list[MovementHistoryRead])
def list_movements(
    variant_id: uuid.UUID | None = None,
    product_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
    supplier_id: uuid.UUID | None = None,
    q: str | None = Query(None, max_length=100),
    user_q: str | None = Query(None, max_length=100),
    movement_type: Literal["IN", "OUT", "ADJUSTMENT"] | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(inventory_db),
    _user: User = Depends(get_current_user),
):
    if any(value is not None and value.tzinfo is None for value in (start_at, end_at)):
        raise HTTPException(422, "Indica la zona horaria de las fechas")
    if start_at and end_at and start_at >= end_at:
        raise HTTPException(422, "El inicio debe ser anterior al fin")
    stmt = (select(InventoryMovement, ProductVariant, Product, Size, Color, User, Supplier.name)
        .join(ProductVariant, ProductVariant.id == InventoryMovement.variant_id)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(Size, Size.id == ProductVariant.size_id)
        .join(Color, Color.id == ProductVariant.color_id)
        .join(User, User.id == InventoryMovement.user_id)
        .outerjoin(Supplier, Supplier.id == InventoryMovement.supplier_id))
    if variant_id:
        stmt = stmt.where(InventoryMovement.variant_id == variant_id)
    if product_id:
        stmt = stmt.where(ProductVariant.product_id == product_id)
    if user_id:
        stmt = stmt.where(InventoryMovement.user_id == user_id)
    if movement_type:
        stmt = stmt.where(InventoryMovement.movement_type == movement_type)
    if supplier_id:
        stmt = stmt.where(InventoryMovement.supplier_id == supplier_id)
    if q and q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(ProductVariant.sku.ilike(term), Product.name.ilike(term), Product.model_reference.ilike(term)))
    if user_q and user_q.strip():
        stmt = stmt.where(User.full_name.ilike(f"%{user_q.strip()}%"))
    if start_at:
        stmt = stmt.where(InventoryMovement.created_at >= start_at.astimezone(timezone.utc))
    if end_at:
        stmt = stmt.where(InventoryMovement.created_at < end_at.astimezone(timezone.utc))
    rows = db.execute(stmt.order_by(InventoryMovement.created_at.desc(), InventoryMovement.id.desc()).limit(limit).offset(offset)).all()
    return [MovementHistoryRead(
        **{field: getattr(m, field) for field in MovementHistoryRead.model_fields if hasattr(m, field)},
        sku=v.sku, product_id=p.id, product_name=p.name, model_reference=p.model_reference,
        size_name=s.name, color_name=c.name, user_name=u.full_name, supplier_name=supplier_name)
        for m, v, p, s, c, u, supplier_name in rows]


@router.get("/inventory/summary", response_model=StockSummary)
def stock_summary(db: Session = Depends(inventory_db), _user: User = Depends(get_current_user)):
    b = InventoryBalance
    stmt = (select(func.count(b.id), func.coalesce(func.sum(b.quantity), 0),
        func.coalesce(func.sum(case((and_(b.quantity > 0, b.minimum_quantity > 0, b.quantity <= b.minimum_quantity), 1), else_=0)), 0),
        func.coalesce(func.sum(case((b.quantity == 0, 1), else_=0)), 0))
        .join(ProductVariant, ProductVariant.id == b.variant_id)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(Size, Size.id == ProductVariant.size_id)
        .join(Color, Color.id == ProductVariant.color_id)
        .where(ProductVariant.is_active.is_(True), Product.is_active.is_(True), Size.is_active.is_(True), Color.is_active.is_(True)))
    variants, units, low, out = db.execute(stmt).one()
    movements = db.scalar(select(func.count(InventoryMovement.id)))
    return StockSummary(variants=variants, units=units, low_stock=low, out_of_stock=out, movements=movements)


@router.get("/inventory/reconciliation", response_model=list[ReconciliationRead])
def reconciliation(
    q: str | None = Query(None, max_length=100),
    discrepancies_only: bool = False,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(inventory_db),
    _user: User = Depends(require_roles("ADMIN", "MANAGER")),
):
    # Compare zero-origin ledger and current balance in one snapshot; never silently repair balances.
    ledger = (select(InventoryMovement.variant_id.label("variant_id"),
        func.sum(InventoryMovement.stock_after - InventoryMovement.stock_before).label("expected"),
        func.count(InventoryMovement.id).label("movement_count"))
        .group_by(InventoryMovement.variant_id).subquery())
    expected = func.coalesce(ledger.c.expected, 0)
    stmt = (select(ProductVariant, Product, Size, Color, InventoryBalance.quantity, expected, func.coalesce(ledger.c.movement_count, 0))
        .join(Product, Product.id == ProductVariant.product_id)
        .join(Size, Size.id == ProductVariant.size_id)
        .join(Color, Color.id == ProductVariant.color_id)
        .outerjoin(InventoryBalance, InventoryBalance.variant_id == ProductVariant.id)
        .outerjoin(ledger, ledger.c.variant_id == ProductVariant.id))
    if q and q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(ProductVariant.sku.ilike(term), Product.name.ilike(term), Product.model_reference.ilike(term)))
    if discrepancies_only:
        stmt = stmt.where(or_(InventoryBalance.quantity.is_(None), InventoryBalance.quantity != expected))
    rows = db.execute(stmt.order_by(Product.name, ProductVariant.sku).offset(offset).limit(limit)).all()
    return [ReconciliationRead(variant_id=v.id, sku=v.sku, product_name=p.name, size_name=s.name, color_name=c.name,
        quantity=quantity, ledger_quantity=expected_qty, difference=None if quantity is None else quantity-expected_qty,
        movement_count=count, consistent=quantity is not None and quantity == expected_qty)
        for v, p, s, c, quantity, expected_qty, count in rows]
