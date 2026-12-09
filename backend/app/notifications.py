"""Live stock alerts and per-user acknowledgements."""
import hashlib
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, and_, or_, case, func
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.demo_workspace import inventory_db
from app.models import InventoryBalance, ProductVariant, Product, Size, Color, StockAlertRead, User
from app.reports import active_stock, serialize_value

router = APIRouter(prefix="/notifications",tags=["Notificaciones"])

class Acknowledge(BaseModel):
    version: str = Field(pattern=r"^[0-9a-f]{64}$")

def version_for(variant_id, quantity, minimum, updated_at):
    return hashlib.sha256(f"{variant_id}:{quantity}:{minimum}:{serialize_value(updated_at)}".encode()).hexdigest()

@router.get("")
def notifications(unread_only: bool=False, offset: int=Query(0,ge=0), limit: int=Query(20,ge=1,le=100),
                  db: Session=Depends(inventory_db),actor: User=Depends(get_current_user)):
    base=active_stock().subquery()
    ack=StockAlertRead
    matched=and_(ack.user_id==actor.id, ack.variant_id==base.c.variant_id)
    read=case((and_(ack.user_id.is_not(None),ack.seen_quantity==base.c.quantity,
        ack.seen_minimum==base.c.minimum_quantity,ack.seen_balance_updated_at==base.c.balance_updated_at),True),else_=False)
    alerts=(select(base.c.variant_id,base.c.product_name,base.c.sku,base.c.size_name,base.c.color_name,base.c.quantity,
        base.c.minimum_quantity,base.c.balance_updated_at,base.c.status,read.label("read"))
        .select_from(base).outerjoin(ack,matched).where(base.c.status.in_(("low","out")))).subquery()
    total,unread=db.execute(select(func.count(),func.coalesce(func.sum(case((alerts.c.read.is_(False),1),else_=0)),0)).select_from(alerts)).one()
    stmt=select(alerts)
    if unread_only:
        stmt=stmt.where(alerts.c.read.is_(False))
    rows=db.execute(stmt.order_by(alerts.c.read,alerts.c.balance_updated_at.desc(),alerts.c.sku).offset(offset).limit(limit)).mappings()
    return {"total":total,"unread":unread,"rows":[{**dict(r),"version":version_for(r["variant_id"],r["quantity"],r["minimum_quantity"],r["balance_updated_at"])} for r in rows]}

@router.post("/{variant_id}/read")
def acknowledge(variant_id:uuid.UUID,payload:Acknowledge,db:Session=Depends(inventory_db),actor:User=Depends(get_current_user)):
    # Lock the target balance so a concurrent stock change cannot be marked as an older alert.
    balance=db.scalar(select(InventoryBalance).where(InventoryBalance.variant_id==variant_id).with_for_update())
    variant=db.get(ProductVariant,variant_id)
    if not balance or not variant or not variant.is_active:
        raise HTTPException(404,"Alerta no disponible")
    product=db.get(Product,variant.product_id)
    size,color=db.get(Size,variant.size_id),db.get(Color,variant.color_id)
    if not product.is_active or not size.is_active or not color.is_active or not (balance.quantity==0 or (balance.minimum_quantity>0 and balance.quantity<=balance.minimum_quantity)):
        raise HTTPException(409,"La alerta ya no está activa")
    version=version_for(variant_id,balance.quantity,balance.minimum_quantity,balance.updated_at)
    if version != payload.version:
        raise HTTPException(409,"La alerta cambió. Actualiza y revisa el nuevo saldo.")
    item=db.get(StockAlertRead,(actor.id,variant_id))
    if not item:
        item=StockAlertRead(user_id=actor.id,variant_id=variant_id)
        db.add(item)
    item.seen_quantity=balance.quantity
    item.seen_minimum=balance.minimum_quantity
    item.seen_balance_updated_at=balance.updated_at
    db.commit()
    return {"read":True}
