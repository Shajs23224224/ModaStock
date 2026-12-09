"""Filtered inventory reports, aggregates, dashboard and bounded exports."""
import csv
import io
import uuid
from datetime import datetime, timezone, timedelta
from typing import Literal
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select, or_, and_, func, case
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.demo_workspace import inventory_db
from app.db_session import get_db
from app.models import Product, ProductVariant, Category, Size, Color, InventoryBalance, InventoryMovement, Supplier, User, Role

router = APIRouter(prefix="/reports", tags=["Reportes"])
STOCK_FIELDS = [("product_name","Producto"),("model_reference","Referencia"),("sku","SKU"),("size_name","Talla"),("color_name","Color"),("quantity","Existencias"),("minimum_quantity","Mínimo"),("status","Estado")]
MOVEMENT_FIELDS = [("created_at","Fecha UTC"),("product_name","Producto"),("sku","SKU"),("movement_type","Tipo"),("adjustment_direction","Dirección"),("quantity","Cantidad"),("stock_before","Antes"),("stock_after","Después"),("user_name","Responsable"),("supplier_name","Proveedor"),("reason","Motivo"),("reference","Referencia")]
TITLES = {"stock": "Existencias", "out-of-stock": "Variantes agotadas", "movements": "Movimientos"}


def active_stock():
    b = InventoryBalance
    state = case((b.quantity == 0, "out"), (and_(b.minimum_quantity > 0, b.quantity <= b.minimum_quantity), "low"), else_="available")
    return (select(ProductVariant.id.label("variant_id"), Product.id.label("product_id"),
        Product.name.label("product_name"), Product.model_reference, ProductVariant.sku,
        Size.id.label("size_id"), Size.name.label("size_name"), Color.id.label("color_id"),
        Color.name.label("color_name"), b.quantity, b.minimum_quantity, b.updated_at.label("balance_updated_at"), state.label("status"),
        func.coalesce(Category.name, "Sin categoría").label("category"))
        .join(ProductVariant, ProductVariant.id == b.variant_id)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(Size, Size.id == ProductVariant.size_id)
        .join(Color, Color.id == ProductVariant.color_id)
        .outerjoin(Category, Category.id == Product.category_id)
        .where(ProductVariant.is_active.is_(True), Product.is_active.is_(True),
               Size.is_active.is_(True), Color.is_active.is_(True)))


def movement_rows():
    m = InventoryMovement
    return (select(m.id, m.variant_id, m.created_at, m.movement_type, m.adjustment_direction, m.quantity,
        m.stock_before, m.stock_after, m.reason, m.reference, Product.id.label("product_id"),
        Product.name.label("product_name"), Product.model_reference, ProductVariant.sku,
        User.full_name.label("user_name"), m.user_id, m.supplier_id, Supplier.name.label("supplier_name"),
        Size.name.label("size_name"), Color.name.label("color_name"))
        .join(ProductVariant, ProductVariant.id == m.variant_id)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(User, User.id == m.user_id)
        .join(Size, Size.id == ProductVariant.size_id)
        .join(Color, Color.id == ProductVariant.color_id)
        .outerjoin(Supplier, Supplier.id == m.supplier_id))


def validate_dates(start_at, end_at):
    if any(v is not None and (v.tzinfo is None or v.utcoffset() is None) for v in (start_at, end_at)):
        raise HTTPException(422, "Las fechas requieren zona horaria")
    if start_at and end_at and start_at >= end_at:
        raise HTTPException(422, "El inicio debe ser anterior al fin")


def make_report(kind, q, stock_status, size_id, color_id, movement_type, supplier_id, user_q, start_at, end_at):
    if kind == "movements":
        validate_dates(start_at, end_at)
        base = movement_rows().subquery()
        stmt = select(base)
        if movement_type:
            stmt = stmt.where(base.c.movement_type == movement_type)
        if supplier_id:
            stmt = stmt.where(base.c.supplier_id == supplier_id)
        if user_q and user_q.strip():
            stmt = stmt.where(base.c.user_name.ilike(f"%{user_q.strip()}%"))
        if start_at:
            stmt = stmt.where(base.c.created_at >= start_at.astimezone(timezone.utc))
        if end_at:
            stmt = stmt.where(base.c.created_at < end_at.astimezone(timezone.utc))
    else:
        base = active_stock().subquery()
        stmt = select(base)
        if kind == "out-of-stock":
            stmt = stmt.where(base.c.status == "out")
        elif stock_status == "alert":
            stmt = stmt.where(base.c.status.in_(("low", "out")))
        elif stock_status != "all":
            stmt = stmt.where(base.c.status == stock_status)
        if size_id:
            stmt = stmt.where(base.c.size_id == size_id)
        if color_id:
            stmt = stmt.where(base.c.color_id == color_id)
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(base.c.product_name.ilike(term), base.c.model_reference.ilike(term), base.c.sku.ilike(term)))
    return stmt.subquery()


def sum_when(value, condition):
    return func.coalesce(func.sum(case((condition, value), else_=0)), 0)


def report_metrics(db, base, kind):
    c = base.c
    if kind == "movements":
        result = db.execute(select(func.count(), sum_when(c.quantity, c.movement_type == "IN"),
            sum_when(c.quantity, c.movement_type == "OUT"),
            sum_when(c.quantity, c.adjustment_direction == "INCREASE"),
            sum_when(c.quantity, c.adjustment_direction == "DECREASE")).select_from(base)).one()
        total, ins, outs, plus, minus = map(int, result)
        return {"total":total,"entries":ins,"exits":outs,"adjustment_increase":plus,"adjustment_decrease":minus,"net":ins-outs+plus-minus}
    total, units, low, out = db.execute(select(func.count(), func.coalesce(func.sum(c.quantity), 0),
        sum_when(1,c.status == "low"), sum_when(1,c.status == "out")).select_from(base)).one()
    return {"total":int(total),"units":int(units),"low_stock":int(low),"out_of_stock":int(out)}


def serialize_value(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
    return str(value)


def csv_cell(value):
    # Spreadsheet applications may execute formula-like text even in quoted cells.
    if value is None:
        return ""
    text = serialize_value(value)
    if isinstance(value, str) and (text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t","\r","\n"))):
        return "'" + text
    return text


def export_csv(rows, fields):
    file = io.StringIO(newline="")
    writer = csv.writer(file)
    writer.writerow([label for _,label in fields])
    for row in rows:
        writer.writerow([csv_cell(row[key]) for key,_ in fields])
    return file.getvalue().encode("utf-8-sig")


def export_pdf(rows, fields, kind):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), rightMargin=28, leftMargin=28, topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=7.5, leading=10, wordWrap="CJK")
    heading = ParagraphStyle("HeaderCell", parent=cell, textColor=colors.white, fontName="Helvetica-Bold")
    table_rows = [[Paragraph(escape(label),heading) for _,label in fields]]
    for row in rows:
        table_rows.append([Paragraph(escape(serialize_value(row[key])).replace("\n","<br/>"),cell) for key,_ in fields])
    width = landscape(A4)[0] - 56
    weights = ([1.5,1,1.2,0.7,0.8,0.7,0.7,0.8] if kind != "movements" else [1.45,1.1,1.15,.7,.7,.55,.55,.55,1,1,1.6,1])
    widths = [width*w/sum(weights) for w in weights]
    table = LongTable(table_rows, colWidths=widths, repeatRows=1, splitByRow=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#243b2d")),("VALIGN",(0,0),(-1,-1),"TOP"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f1f5f0")]),("GRID",(0,0),(-1,-1),0.3,colors.HexColor("#d5ddd4")),
        ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4)]))
    metrics = f"Registros: {len(rows)}"
    if kind == "movements":
        metrics += f" | Entradas: {sum(r['quantity'] for r in rows if r['movement_type']=='IN')} | Salidas: {sum(r['quantity'] for r in rows if r['movement_type']=='OUT')}"
        metrics += f" | Ajustes +: {sum(r['quantity'] for r in rows if r['adjustment_direction']=='INCREASE')} | Ajustes -: {sum(r['quantity'] for r in rows if r['adjustment_direction']=='DECREASE')}"
    else:
        metrics += f" | Unidades: {sum(r['quantity'] for r in rows)}"
    story=[Paragraph("MODASTOCK | "+TITLES[kind],styles["Title"]),
           Paragraph("Generado UTC: "+datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),styles["Normal"]),
           Paragraph(metrics,styles["Normal"]),Spacer(1,12),table]
    def footer(canvas, _doc):
        canvas.setFont("Helvetica",8)
        canvas.drawRightString(landscape(A4)[0]-28,16,f"Página {canvas.getPageNumber()}")
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()


@router.get("/dashboard")
def dashboard(db: Session = Depends(inventory_db), actor: User = Depends(get_current_user)):
    """Indicadores del inventario asignado a la cuenta. La demostración usa un inventario privado."""
    stock = active_stock().subquery()
    metrics = report_metrics(db,stock,"stock")
    total, active = db.execute(select(func.count(Product.id),sum_when(1,Product.is_active.is_(True)))).one()
    movement_total = db.scalar(select(func.count(InventoryMovement.id)))
    today = datetime.now(timezone.utc).date()
    first = today-timedelta(days=29)
    start = datetime.combine(first,datetime.min.time(),tzinfo=timezone.utc)
    end = datetime.combine(today+timedelta(days=1),datetime.min.time(),tzinfo=timezone.utc)
    m = InventoryMovement
    date_col = func.date(func.timezone("UTC",m.created_at)) if db.get_bind().dialect.name == "postgresql" else func.date(m.created_at)
    grouped = db.execute(select(date_col.label("day"),sum_when(m.quantity,m.movement_type=="IN"),
        sum_when(m.quantity,m.movement_type=="OUT"),sum_when(m.quantity,m.adjustment_direction=="INCREASE"),
        sum_when(m.quantity,m.adjustment_direction=="DECREASE")).where(m.created_at>=start,m.created_at<end).group_by(date_col)).all()
    by_day={str(row[0]): list(map(int,row[1:])) for row in grouped}
    trend=[]
    for offset in range(30):
        day=(first+timedelta(days=offset)).isoformat()
        ins,outs,plus,minus=by_day.get(day,[0,0,0,0])
        trend.append({"day":day,"entries":ins,"exits":outs,"adjustment_increase":plus,"adjustment_decrease":minus})
    categories=db.execute(select(stock.c.category,func.sum(stock.c.quantity).label("units")).group_by(stock.c.category).order_by(func.sum(stock.c.quantity).desc(),stock.c.category).limit(10)).all()
    recent=db.scalars(select(Product).where(Product.is_active.is_(True)).order_by(Product.created_at.desc(),Product.id.desc()).limit(5)).all()
    return {"products_total":int(total),"products_active":int(active),"variants":metrics["total"],"units":metrics["units"],
        "low_stock":metrics["low_stock"],"out_of_stock":metrics["out_of_stock"],"movements":movement_total,"trend":trend,
        "categories":[{"name":c,"units":int(n)} for c,n in categories],
        "recent_products":[{"id":p.id,"name":p.name,"model_reference":p.model_reference,"is_active":p.is_active,"created_at":p.created_at} for p in recent]}


@router.get("/{kind}")
def report(kind: Literal["stock","out-of-stock","movements"],
           format: Literal["json","csv","pdf"]="json",
           q: str=Query("",max_length=100),
           stock_status: Literal["all","available","low","out","alert"]="all",
           size_id: uuid.UUID|None=None, color_id: uuid.UUID|None=None,
           movement_type: Literal["IN","OUT","ADJUSTMENT"]|None=None,
           supplier_id: uuid.UUID|None=None,user_q: str|None=Query(None,max_length=100),
           start_at: datetime|None=None,end_at: datetime|None=None,
           offset: int=Query(0,ge=0),limit: int=Query(20,ge=1,le=100),
           identity_db: Session=Depends(get_db),
           db: Session=Depends(inventory_db),actor: User=Depends(get_current_user)):
    base=make_report(kind,q,stock_status,size_id,color_id,movement_type,supplier_id,user_q,start_at,end_at)
    stmt=select(base).order_by(base.c.created_at.desc(),base.c.id.desc()) if kind=="movements" else select(base).order_by(base.c.product_name,base.c.sku)
    if format=="json":
        metrics=report_metrics(db,base,kind)
        rows=[dict(r) for r in db.execute(stmt.offset(offset).limit(limit)).mappings()]
        return {"metrics":metrics,"rows":rows}
    if identity_db.get(Role,actor.role_id).name not in ("ADMIN","MANAGER"):
        raise HTTPException(403,"Solo ADMIN o MANAGER pueden exportar reportes")
    cap=5000 if format=="csv" else 1000
    rows=[dict(r) for r in db.execute(stmt.limit(cap+1)).mappings()]
    if len(rows)>cap:
        raise HTTPException(422,f"El reporte supera {cap} registros. Aplica filtros para exportarlo completo.")
    fields=MOVEMENT_FIELDS if kind=="movements" else STOCK_FIELDS
    content=export_csv(rows,fields) if format=="csv" else export_pdf(rows,fields,kind)
    return Response(content,media_type="text/csv; charset=utf-8" if format=="csv" else "application/pdf",headers={
        "Content-Disposition":f'attachment; filename="modastock-{kind}.{format}"',"Cache-Control":"no-store"})
