"""Idempotent bootstrap for an optional demo account and apparel catalog.

Set DEMO_ACCOUNT_PASSWORD in the deployment environment to enable it.
The public registration endpoint remains STAFF-only.
"""
import os

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from app.demo_catalog import APPAREL, DENIM, SHOES, PALETTE, collection
from app.demo_workspace import demo_engine, prepare_demo

from app.db_session import get_session_factory
from app.models import (
    Category,
    Color,
    InventoryBalance,
    InventoryMovement,
    Product,
    ProductVariant,
    Role,
    Size,
    User,
)
from app.security import hash_password

DEMO_EMAIL = os.getenv("DEMO_ACCOUNT_EMAIL", "demo@modastock.app").strip().lower()
DEMO_NAME = os.getenv("DEMO_ACCOUNT_NAME", "Cuenta de demostración").strip()
DEMO_PASSWORD = os.getenv("DEMO_ACCOUNT_PASSWORD", "")

CATEGORIES = {
    "Camisetas": "Camisetas y prendas superiores.",
    "Camisas": "Camisas casuales.",
    "Pantalones": "Pantalones y denim.",
    "Buzos": "Buzos y prendas exteriores.",
}
PRODUCTS = [
    {
        "name": "Camiseta básica oversize",
        "reference": "DEMO-CAM-001",
        "description": "Camiseta unisex de algodón, corte oversize.",
        "category": "Camisetas",
        "variants": [("M", "Negro", "DEMO-CAM001-M-NEG", 18), ("L", "Blanco", "DEMO-CAM001-L-BLA", 12)],
    },
    {
        "name": "Camisa de lino",
        "reference": "DEMO-CAM-002",
        "description": "Camisa ligera de lino para uso casual.",
        "category": "Camisas",
        "variants": [("M", "Beige", "DEMO-CAM002-M-BEI", 9)],
    },
    {
        "name": "Jean recto clásico",
        "reference": "DEMO-JEA-001",
        "description": "Jean de corte recto en denim azul.",
        "category": "Pantalones",
        "variants": [("32", "Azul", "DEMO-JEA001-32-AZU", 14)],
    },
    {
        "name": "Hoodie urbano",
        "reference": "DEMO-HOO-001",
        "description": "Buzo con capota de ajuste cómodo.",
        "category": "Buzos",
        "variants": [("M", "Gris", "DEMO-HOO001-M-GRI", 7)],
    },
]


PRODUCTS.extend(collection())
SIZES = list(enumerate(dict.fromkeys((*APPAREL, *DENIM, *SHOES, "Única")), start=1))
COLORS = list(PALETTE.values())


def seed_catalog(db, actor):
    # Batch lookups and flushes keep startup bounded on a network database.
    categories = {row.name: row for row in db.scalars(select(Category))}
    for item in PRODUCTS:
        name = item["category"]
        if name not in categories:
            categories[name] = Category(name=name, description=CATEGORIES.get(name, name))
            db.add(categories[name])
    sizes = {row.name: row for row in db.scalars(select(Size))}
    for order, name in SIZES:
        if name not in sizes:
            sizes[name] = Size(name=name, sort_order=order)
            db.add(sizes[name])
    colors = {row.name: row for row in db.scalars(select(Color))}
    for name, hex_code in COLORS:
        if name not in colors:
            colors[name] = Color(name=name, hex_code=hex_code)
            db.add(colors[name])
    db.flush()

    products = {p.model_reference: p for p in db.scalars(select(Product))}
    for item in PRODUCTS:
        ref = item["reference"]
        if ref not in products:
            products[ref] = Product(name=item["name"], model_reference=ref,
                                    description=item["description"], category_id=categories[item["category"]].id)
            db.add(products[ref])
    db.flush()

    existing = list(db.scalars(select(ProductVariant)))
    skus = {v.sku for v in existing}
    options = {(v.product_id, v.size_id, v.color_id) for v in existing}
    additions = []
    for item in PRODUCTS:
        product_id = products[item["reference"]].id
        for size, color, sku, quantity in item["variants"]:
            size_id, color_id = sizes[size].id, colors[color].id
            if sku in skus or (product_id, size_id, color_id) in options:
                continue
            variant = ProductVariant(product_id=product_id, size_id=size_id, color_id=color_id, sku=sku)
            db.add(variant)
            additions.append((variant, quantity))
    db.flush()
    for variant, quantity in additions:
        db.add(InventoryBalance(variant_id=variant.id, quantity=quantity, minimum_quantity=3))
        if quantity:
            db.add(InventoryMovement(variant_id=variant.id, user_id=actor.id, movement_type="IN",
                                     quantity=quantity, stock_before=0, stock_after=quantity,
                                     reason="Carga inicial de inventario de demostración",
                                     reference=variant.sku, idempotency_key=f"demo-opening-{variant.sku}"))


def seed_demo():
    if DEMO_PASSWORD and len(DEMO_PASSWORD) < 12:
        raise ValueError("DEMO_ACCOUNT_PASSWORD must contain at least 12 characters.")
    with get_session_factory()() as primary, primary.begin():
        if primary.bind.dialect.name == "postgresql":
            primary.execute(text("SELECT pg_advisory_xact_lock(650281943)"))
        user = primary.scalar(select(User).where(func.lower(User.email) == DEMO_EMAIL))
        if not DEMO_PASSWORD:
            # Recover an already provisioned legacy identity only with its original seed provenance.
            legacy = user and primary.scalar(select(InventoryMovement.id).where(
                InventoryMovement.user_id == user.id,
                InventoryMovement.idempotency_key == "demo-opening-DEMO-CAM001-M-NEG",
                InventoryMovement.reason == "Carga inicial de inventario de demostración"))
            if not user or not (user.private_demo or legacy):
                print("No configured demo account; skipping private inventory.")
                return
        role = primary.scalar(select(Role).where(Role.name == "MANAGER"))
        if role is None:
            raise RuntimeError("Run app.seed_roles first.")
        if user is None:
            user = User(email=DEMO_EMAIL, full_name=DEMO_NAME, role_id=role.id,
                        password_hash=hash_password(DEMO_PASSWORD))
            primary.add(user)
            primary.flush()
        prepare_demo(user.id)
        with Session(demo_engine(user.id)) as workspace, workspace.begin():
            mirror = workspace.get(User, user.id)
            if mirror is None:
                local_role = Role(id=role.id, name="MANAGER")
                workspace.add(local_role)
                workspace.flush()
                mirror = User(id=user.id, role_id=role.id, email=user.email,
                              full_name=user.full_name, password_hash="disabled")
                workspace.add(mirror)
                workspace.flush()
            seed_catalog(workspace, mirror)
        # Activate routing only after the private inventory commits successfully.
        user.private_demo = True
    print(f"Private demo ready: {len(PRODUCTS)} products, "
          f"{sum(len(item['variants']) for item in PRODUCTS)} variants.")


if __name__ == "__main__":
    seed_demo()
