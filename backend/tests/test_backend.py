import uuid

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db_base import Base
from app.db_session import get_db
from app.inventory import register_movement
from app.main import app
from app.models import Color, InventoryBalance, Product, ProductVariant, Role, Size, User
from app.schemas import MovementCreate
from app.security import create_access_token, verify_password


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, expire_on_commit=False)()
    yield session
    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def users(db):
    admin_role = Role(name="ADMIN")
    staff_role = Role(name="STAFF")
    db.add_all([admin_role, staff_role])
    db.flush()
    admin = User(
        role_id=admin_role.id,
        email="admin@example.com",
        password_hash="test-only",
        full_name="Admin Test",
    )
    staff = User(
        role_id=staff_role.id,
        email="staff@example.com",
        password_hash="test-only",
        full_name="Staff Test",
    )
    db.add_all([admin, staff])
    db.commit()
    return {
        "admin": admin,
        "staff": staff,
        "admin_headers": {"Authorization": f"Bearer {create_access_token(str(admin.id), 'ADMIN')}"},
        "staff_headers": {"Authorization": f"Bearer {create_access_token(str(staff.id), 'STAFF')}"},
    }


@pytest.fixture()
def client(db):
    def override():
        yield db

    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def create_variant(db, suffix="001", quantity=0):
    product = Product(name=f"Camisa {suffix}", model_reference=f"CAM-{suffix}")
    size = Size(name=f"M-{suffix}")
    color = Color(name=f"Azul-{suffix}", hex_code="#0000FF")
    db.add_all([product, size, color])
    db.flush()
    variant = ProductVariant(
        product_id=product.id,
        size_id=size.id,
        color_id=color.id,
        sku=f"CAM-{suffix}-M-AZU",
    )
    db.add(variant)
    db.flush()
    balance = InventoryBalance(variant_id=variant.id, quantity=quantity)
    db.add(balance)
    db.commit()
    return variant, balance


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_registration_assigns_staff_and_login_returns_usable_token(client, db, users):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Usuario de prueba",
            "email": "new-user@example.com",
            "password": "password-test-2026",
        },
    )
    assert response.status_code == 201
    created = db.query(User).filter_by(email="new-user@example.com").one()
    assert db.get(Role, created.role_id).name == "STAFF"
    assert verify_password("password-test-2026", created.password_hash)

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "new-user@example.com", "password": "password-test-2026"},
    )
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"
    profile = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert profile.status_code == 200
    assert profile.json()["role"] == "STAFF"


def test_invalid_credentials_and_invalid_token_are_rejected(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "wrong-password"},
    )
    assert login.status_code == 401
    profile = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )
    assert profile.status_code == 401


def test_products_require_auth_and_reject_duplicate_reference(client, users):
    payload = {"name": "Camiseta", "model_reference": "CAM-001"}
    assert client.post("/api/v1/products", json=payload).status_code == 401
    created = client.post("/api/v1/products", json=payload, headers=users["admin_headers"])
    assert created.status_code == 201
    listed = client.get("/api/v1/products", headers=users["staff_headers"])
    assert listed.status_code == 200
    assert listed.json()[0]["name"] == "Camiseta"
    duplicate = client.post("/api/v1/products", json=payload, headers=users["admin_headers"])
    assert duplicate.status_code == 409


def test_variant_initializes_balance_and_requires_manager_role(client, db, users):
    product = Product(name="Pantalón", model_reference="PAN-01")
    size = Size(name="M")
    color = Color(name="Negro", hex_code="#000000")
    db.add_all([product, size, color])
    db.commit()
    payload = {
        "size_id": str(size.id),
        "color_id": str(color.id),
        "sku": "PAN-M-NEG",
        "minimum_quantity": 2,
    }
    denied = client.post(
        f"/api/v1/products/{product.id}/variants",
        json=payload,
        headers=users["staff_headers"],
    )
    assert denied.status_code == 403
    created = client.post(
        f"/api/v1/products/{product.id}/variants",
        json=payload,
        headers=users["admin_headers"],
    )
    assert created.status_code == 201
    stock = client.get(
        f"/api/v1/variants/{created.json()['id']}/stock",
        headers=users["staff_headers"],
    )
    assert stock.status_code == 200
    assert stock.json()["quantity"] == 0
    assert stock.json()["minimum_quantity"] == 2


def test_movement_route_requires_authentication(client):
    assert client.post("/api/v1/inventory/movements", json={}).status_code == 401


def test_authenticated_staff_can_register_idempotent_movement_through_api(client, db, users):
    variant, balance = create_variant(db, "API-001", quantity=4)
    payload = {
        "variant_id": str(variant.id),
        "movement_type": "IN",
        "quantity": 3,
        "reason": "Recepción de mercancía",
    }
    headers = {
        **users["staff_headers"],
        "Idempotency-Key": "api-movement-001",
    }
    first = client.post("/api/v1/inventory/movements", json=payload, headers=headers)
    retry = client.post("/api/v1/inventory/movements", json=payload, headers=headers)

    assert first.status_code == 201
    assert retry.status_code == 201
    assert retry.json()["id"] == first.json()["id"]
    db.refresh(balance)
    assert balance.quantity == 7


def test_movement_service_prevents_negative_stock_and_rolls_back(db, users):
    variant, balance = create_variant(db, "002", quantity=8)
    incoming = MovementCreate(
        variant_id=variant.id, movement_type="OUT", quantity=3, reason="Venta"
    )
    movement = register_movement(db, incoming, users["staff"].id, "out-001")
    assert (movement.stock_before, movement.stock_after) == (8, 5)

    with pytest.raises(HTTPException) as error:
        register_movement(
            db,
            MovementCreate(
                variant_id=variant.id,
                movement_type="OUT",
                quantity=99,
                reason="Venta",
            ),
            users["staff"].id,
        )
    assert error.value.status_code == 409
    db.refresh(balance)
    assert balance.quantity == 5


def test_idempotent_retry_returns_original_movement(db, users):
    variant, balance = create_variant(db, "003")
    payload = MovementCreate(
        variant_id=variant.id, movement_type="IN", quantity=5, reason="Compra"
    )
    first = register_movement(db, payload, users["staff"].id, "retry-001")
    retry = register_movement(db, payload, users["staff"].id, "retry-001")
    assert retry.id == first.id
    db.refresh(balance)
    assert balance.quantity == 5


def test_idempotency_key_cannot_be_reused_for_a_different_operation(db, users):
    variant, balance = create_variant(db, "004")
    original = MovementCreate(
        variant_id=variant.id, movement_type="IN", quantity=5, reason="Compra"
    )
    register_movement(db, original, users["staff"].id, "same-key")
    changed = MovementCreate(
        variant_id=variant.id, movement_type="IN", quantity=6, reason="Compra"
    )
    with pytest.raises(HTTPException) as error:
        register_movement(db, changed, users["staff"].id, "same-key")
    assert error.value.status_code == 409
    db.refresh(balance)
    assert balance.quantity == 5


def test_adjustment_increase_and_decrease_preserve_stock_ledger(db, users):
    variant, balance = create_variant(db, "005", quantity=10)
    increase = register_movement(
        db,
        MovementCreate(
            variant_id=variant.id,
            movement_type="ADJUSTMENT",
            adjustment_direction="INCREASE",
            quantity=2,
            reason="Conteo físico",
        ),
        users["staff"].id,
    )
    decrease = register_movement(
        db,
        MovementCreate(
            variant_id=variant.id,
            movement_type="ADJUSTMENT",
            adjustment_direction="DECREASE",
            quantity=3,
            reason="Corrección de conteo",
        ),
        users["staff"].id,
    )
    assert (increase.stock_before, increase.stock_after) == (10, 12)
    assert (decrease.stock_before, decrease.stock_after) == (12, 9)
    db.refresh(balance)
    assert balance.quantity == 9


def test_minimum_stock_update_requires_manager_and_rejects_negative(client, db, users):
    variant, _ = create_variant(db, "006")
    endpoint = f"/api/v1/variants/{variant.id}/minimum-stock"
    denied = client.patch(endpoint, json={"minimum_quantity": 4}, headers=users["staff_headers"])
    assert denied.status_code == 403
    invalid = client.patch(endpoint, json={"minimum_quantity": -1}, headers=users["admin_headers"])
    assert invalid.status_code == 422
    updated = client.patch(endpoint, json={"minimum_quantity": 4}, headers=users["admin_headers"])
    assert updated.status_code == 200
    assert updated.json()["minimum_quantity"] == 4

def test_phase11_catalog_master_crud_and_permissions(client, users):
    admin, staff = users["admin_headers"], users["staff_headers"]
    for kind, data in [
        ("categories", {"name": "Ropa", "description": "Categoría"}),
        ("brands", {"name": "Moda local"}),
        ("sizes", {"name": "XL", "sort_order": 4}),
        ("colors", {"name": "Verde", "hex_code": "#00ff00"}),
    ]:
        path = f"/api/v1/admin/masters/{kind}"
        assert client.post(path, json=data, headers=staff).status_code == 403
        created = client.post(path, json=data, headers=admin)
        assert created.status_code == 201, created.text
        identifier = created.json()["id"]
        assert client.post(path, json=data, headers=admin).status_code == 409
        updated = client.put(f"{path}/{identifier}", json={**data, "is_active": False}, headers=admin)
        assert updated.status_code == 200 and not updated.json()["is_active"]
        assert client.get(path, headers=admin).json()[0]["id"] == identifier


def test_phase11_product_filters_and_logical_deactivation(client, users):
    a, s = users["admin_headers"], users["staff_headers"]
    brand = client.post("/api/v1/admin/masters/brands", json={"name": "Marca"}, headers=a).json()
    category = client.post("/api/v1/admin/masters/categories", json={"name": "Categoría"}, headers=a).json()
    payload = {"name": "Camisa lino", "model_reference": "LIN-1", "brand_id": brand["id"], "category_id": category["id"]}
    created = client.post("/api/v1/products", json=payload, headers=a)
    assert created.status_code == 201, created.text
    identifier = created.json()["id"]
    assert client.get("/api/v1/products", params={"q": "lino", "brand_id": brand["id"]}, headers=s).json()[0]["id"] == identifier
    assert client.put(f"/api/v1/admin/products/{identifier}", json=payload, headers=s).status_code == 403
    updated = client.put(f"/api/v1/admin/products/{identifier}", json={**payload, "name": "Camisa editada", "is_active": False}, headers=a)
    assert updated.status_code == 200 and not updated.json()["is_active"]
    assert client.get("/api/v1/products", headers=s).json() == []
    assert client.get("/api/v1/admin/products?status=inactive", headers=a).json()[0]["name"] == "Camisa editada"


def test_phase11_variant_generation_update_and_history(client, db, users):
    a = users["admin_headers"]
    size = client.post("/api/v1/admin/masters/sizes", json={"name": "M"}, headers=a).json()
    color = client.post("/api/v1/admin/masters/colors", json={"name": "Azul"}, headers=a).json()
    product = client.post("/api/v1/products", json={"name": "Camisa", "model_reference": "CAM-111"}, headers=a).json()
    endpoint = f"/api/v1/products/{product['id']}/variants"
    data = {"size_id": size["id"], "color_id": color["id"]}
    created = client.post(endpoint, json=data, headers=a)
    assert created.status_code == 201, created.text
    v = created.json()
    assert v["sku"].startswith("SKU-")
    assert client.post(endpoint, json=data, headers=a).status_code == 409
    path = f"/api/v1/admin/variants/{v['id']}"
    assert client.put(path, json={**data,"sku":"CAM-M-AZ"}, headers=a).status_code == 200
    movement = {"variant_id": v["id"], "movement_type":"IN","quantity":2,"reason":"Entrada"}
    assert client.post("/api/v1/inventory/movements",json=movement,headers={**a,"Idempotency-Key":"phase11-in"}).status_code == 201
    assert client.put(path,json={**data,"sku":"OTRO"},headers=a).status_code == 409
    assert client.put(path,json={**data,"sku":"CAM-M-AZ","is_active":False},headers=a).status_code == 409
    assert client.post("/api/v1/inventory/movements",json={**movement,"movement_type":"OUT"},headers={**a,"Idempotency-Key":"phase11-out"}).status_code == 201
    assert client.put(path,json={**data,"sku":"CAM-M-AZ","is_active":False},headers=a).status_code == 200
    assert client.get(f"/api/v1/admin/products/{product['id']}/variants",headers=a).json()[0]["is_active"] is False
    assert len(client.get("/api/v1/inventory/movements",headers=a).json()) == 2


def test_phase11_inactive_parent_blocks_movements_and_preserves_records(client, db, users):
    a = users["admin_headers"]
    variant, _ = create_variant(db, "archived")
    product = db.get(Product, variant.product_id)
    payload = {"name": product.name, "model_reference":product.model_reference,"is_active":False}
    assert client.put(f"/api/v1/admin/products/{product.id}", json=payload, headers=a).status_code == 200
    response = client.post("/api/v1/inventory/movements",json={"variant_id":str(variant.id),"movement_type":"IN","quantity":1,"reason":"Entrada"},headers={**a,"Idempotency-Key":"phase11-archived"})
    assert response.status_code == 409


def test_phase11_admin_user_management(client, db, users):
    a, s = users["admin_headers"], users["staff_headers"]
    db.add(Role(name="MANAGER"))
    db.commit()
    payload = {"email":"manager@example.com","full_name":"Gerente Prueba","role":"MANAGER","password":"password-manager-2026","is_active":True}
    path = "/api/v1/admin/users"
    assert client.get(path, headers=s).status_code == 403
    assert client.post(path, json=payload, headers=s).status_code == 403
    created = client.post(path, json=payload, headers=a)
    assert created.status_code == 201, created.text
    item = created.json()
    assert item["role"] == "MANAGER" and "password_hash" not in item
    assert verify_password(payload["password"], db.get(User, uuid.UUID(item["id"])).password_hash)
    changed = {k:v for k,v in payload.items() if k!="password"}
    updated = client.put(f"{path}/{item['id']}",json={**changed,"role":"STAFF","is_active":False},headers=a)
    assert updated.status_code == 200 and not updated.json()["is_active"]
    assert client.post("/api/v1/auth/login",json={"email":payload["email"],"password":payload["password"]}).status_code == 401
    actor = users["admin"]
    assert client.put(f"{path}/{actor.id}",json={"email":actor.email,"full_name":actor.full_name,"role":"STAFF","is_active":True},headers=a).status_code == 409


def test_phase12_stock_filters_alerts_and_summary(client, db, users):
    a = users["admin_headers"]
    out, _ = create_variant(db, "zero", quantity=0)
    low, low_balance = create_variant(db, "low", quantity=2)
    available, _ = create_variant(db, "available", quantity=15)
    low_balance.minimum_quantity = 3
    db.commit()
    path = "/api/v1/inventory/stock"
    assert client.get(path).status_code == 401
    response = client.get(path, params={"stock_status": "alert"}, headers=a)
    assert response.status_code == 200
    alerts = {i["id"]:i for i in response.json()}
    assert set(alerts) == {str(out.id), str(low.id)}
    assert alerts[str(out.id)]["out_of_stock"] and not alerts[str(out.id)]["low_stock"]
    assert alerts[str(low.id)]["low_stock"] and not alerts[str(low.id)]["out_of_stock"]
    assert {v["id"] for v in client.get(path, params={"stock_status": "available"}, headers=a).json()} == {str(available.id)}
    assert client.get(path,params={"size_id":str(low.size_id),"color_id":str(low.color_id)},headers=a).json()[0]["id"]==str(low.id)
    assert client.get(path,params={"q":available.sku},headers=a).json()[0]["id"]==str(available.id)
    assert len(client.get(path,params={"limit":1,"offset":1},headers=a).json())==1
    assert client.get("/api/v1/inventory/summary",headers=a).json() == {
        "variants":3,"units":17,"low_stock":1,"out_of_stock":1,"movements":0}


def test_phase12_history_filters_and_actor_details(client, db, users):
    from datetime import datetime, timezone, timedelta
    from app.models import InventoryMovement
    a, s = users["admin_headers"], users["staff_headers"]
    v,_=create_variant(db,"history")
    path="/api/v1/inventory/movements"
    base={"variant_id":str(v.id),"quantity":5,"reason":"Recepción"}
    first=client.post(path,json={**base,"movement_type":"IN"},headers={**s,"Idempotency-Key":"hist-first"})
    assert first.status_code==201,first.text
    second=client.post(path,json={**base,"movement_type":"OUT","quantity":2},headers={**a,"Idempotency-Key":"hist-second"})
    assert second.status_code==201,second.text
    day=datetime(2026,12,1,12,tzinfo=timezone.utc)
    db.get(InventoryMovement,uuid.UUID(first.json()["id"])).created_at=day
    db.get(InventoryMovement,uuid.UUID(second.json()["id"])).created_at=day+timedelta(days=2)
    db.commit()
    filters={"q":v.sku,"user_q":"Staff","movement_type":"IN","start_at":day.isoformat(),"end_at":(day+timedelta(days=1)).isoformat()}
    result=client.get(path,params=filters,headers=a)
    assert result.status_code==200,result.text
    rows=result.json()
    assert len(rows)==1 and rows[0]["user_name"]=="Staff Test" and rows[0]["sku"]==v.sku
    assert rows[0]["stock_before"]==0 and rows[0]["stock_after"]==5
    assert len(client.get(path,params={"product_id":str(v.product_id),"user_id":str(users["admin"].id)},headers=a).json())==1
    assert client.get(path,params={"start_at":"2026-12-01T12:00:00"},headers=a).status_code==422
    assert client.get(path,params={"start_at":"2026-12-03T00:00:00Z","end_at":"2026-12-01T00:00:00Z"},headers=a).status_code==422


def test_phase12_adjustments_authorization_stale_count_and_retry(client, db, users):
    a,s=users["admin_headers"],users["staff_headers"]
    v,balance=create_variant(db,"count")
    path="/api/v1/inventory/movements"
    payload={"variant_id":str(v.id),"movement_type":"IN","quantity":10,"reason":"Inicial"}
    assert client.post(path,json=payload,headers=a).status_code==422
    assert client.post(path,json=payload,headers={**a,"Idempotency-Key":"initial"}).status_code==201
    count={"variant_id":str(v.id),"movement_type":"ADJUSTMENT","adjustment_direction":"DECREASE","quantity":3,"reason":"Conteo físico","expected_stock":10}
    assert client.post(path,json=count,headers={**s,"Idempotency-Key":"deny-count"}).status_code==403
    stale=client.post(path,json={**count,"expected_stock":9},headers={**a,"Idempotency-Key":"stale-count"})
    assert stale.status_code==409
    first=client.post(path,json=count,headers={**a,"Idempotency-Key":"count-1"})
    assert first.status_code==201,first.text
    retry=client.post(path,json=count,headers={**a,"Idempotency-Key":"count-1"})
    assert retry.status_code==201 and retry.json()["id"]==first.json()["id"]
    assert client.post(path,json={**count,"expected_stock":7},headers={**a,"Idempotency-Key":"count-1"}).status_code==409
    db.refresh(balance)
    assert balance.quantity==7
    assert len(client.get(path,headers=a).json())==2
    assert client.post(path,json={**count,"reason":"   "},headers={**a,"Idempotency-Key":"blank"}).status_code==422


def test_phase12_reconciliation_is_read_only_and_detects_differences(client, db, users):
    a,s=users["admin_headers"],users["staff_headers"]
    v,balance=create_variant(db,"reconciled")
    broken, broken_balance=create_variant(db,"different",quantity=2)
    missing, missing_balance=create_variant(db,"missing")
    db.delete(missing_balance)
    db.commit()
    register_movement(db,MovementCreate(variant_id=v.id,movement_type="IN",quantity=8,reason="Inicial"),users["admin"].id,"rec-in")
    register_movement(db,MovementCreate(variant_id=v.id,movement_type="OUT",quantity=3,reason="Venta"),users["admin"].id,"rec-out")
    path="/api/v1/inventory/reconciliation"
    assert client.get(path,headers=s).status_code==403
    rows={i["variant_id"]:i for i in client.get(path,headers=a).json()}
    assert rows[str(v.id)]["consistent"] and rows[str(v.id)]["ledger_quantity"]==5
    assert rows[str(broken.id)]["difference"]==2 and not rows[str(broken.id)]["consistent"]
    assert rows[str(missing.id)]["quantity"] is None and not rows[str(missing.id)]["consistent"]
    only=client.get(path,params={"discrepancies_only":True},headers=a).json()
    assert {r["variant_id"] for r in only}=={str(broken.id),str(missing.id)}
    db.refresh(broken_balance)
    assert broken_balance.quantity==2
    db.refresh(balance)
    assert balance.quantity==5


def test_phase12_invalid_quantity_and_overflow_are_rejected(client,db,users):
    a=users["admin_headers"]
    v,balance=create_variant(db,"overflow",quantity=2147483647)
    data={"variant_id":str(v.id),"movement_type":"IN","quantity":1,"reason":"Entrada"}
    path="/api/v1/inventory/movements"
    assert client.post(path,json=data,headers={**a,"Idempotency-Key":"overflow"}).status_code==422
    assert client.post(path,json={**data,"quantity":True},headers={**a,"Idempotency-Key":"invalid"}).status_code==422
    assert client.post(path,json={**data,"quantity":1.5},headers={**a,"Idempotency-Key":"decimal"}).status_code==422
    db.refresh(balance)
    assert balance.quantity==2147483647


def test_phase13_reports_dashboard_filters_and_exports(client, db, users):
    import csv
    import io
    from datetime import datetime, timezone, timedelta
    a,s=users["admin_headers"],users["staff_headers"]
    v,b=create_variant(db,"report")
    empty,eb=create_variant(db,"empty")
    db.get(Product,v.product_id).name="=Prenda"
    b.minimum_quantity=5
    db.add_all([Product(name=f"Extra {i}",model_reference=f"EXTRA-{i}") for i in range(105)])
    db.commit()
    path="/api/v1/inventory/movements"
    for key,kind,amount in [("in","IN",8),("out","OUT",4)]:
        r=client.post(path,json={"variant_id":str(v.id),"movement_type":kind,"quantity":amount,"reason":"Prueba"},headers={**a,"Idempotency-Key":key})
        assert r.status_code==201,r.text
    root="/api/v1/reports"
    dash=client.get(root+"/dashboard",headers=s).json()
    assert dash["products_total"]==107 and dash["variants"]==2 and dash["units"]==4
    assert dash["low_stock"]==1 and dash["out_of_stock"]==1 and dash["movements"]==2
    assert len(dash["trend"])==30 and sum(day["entries"] for day in dash["trend"])==8
    stock=client.get(root+"/stock",params={"limit":1},headers=s).json()
    assert stock["metrics"]=={"total":2,"units":4,"low_stock":1,"out_of_stock":1}
    assert len(stock["rows"])==1
    assert client.get(root+"/stock",params={"offset":4},headers=s).json()["rows"]==[]
    assert client.get(root+"/out-of-stock",headers=s).json()["rows"][0]["variant_id"]==str(empty.id)
    now=datetime.now(timezone.utc)
    query={"start_at":(now-timedelta(days=1)).isoformat(),"end_at":(now+timedelta(days=1)).isoformat(),"movement_type":"OUT"}
    r=client.get(root+"/movements",params=query,headers=s)
    assert r.status_code==200,r.text
    assert r.json()["metrics"]["net"]==-4 and r.json()["rows"][0]["variant_id"]==str(v.id)
    assert client.get(root+"/movements",params={"start_at":"2026-01-01T00:00:00"},headers=a).status_code==422
    assert client.get(root+"/stock",params={"format":"csv"},headers=s).status_code==403
    csv_response=client.get(root+"/stock",params={"format":"csv","limit":1},headers=a)
    assert csv_response.status_code==200
    rows=list(csv.reader(io.StringIO(csv_response.content.decode("utf-8-sig"))))
    assert len(rows)==3 and any(r[0]=="'=Prenda" for r in rows)
    for kind in ("stock","movements","out-of-stock"):
        pdf=client.get(root+"/"+kind,params={"format":"pdf"},headers=a)
        assert pdf.status_code==200 and pdf.content.startswith(b"%PDF")
    assert client.get(root+"/stock",params={"format":"pdf","q":"no match"},headers=a).content.startswith(b"%PDF")


def test_phase13_supplier_history_and_audit(client,db,users):
    a,s=users["admin_headers"],users["staff_headers"]
    v,_=create_variant(db,"supplier")
    root="/api/v1/suppliers"
    payload={"name":"Proveedor Uno","email":"contact@example.com","contact_name":"Contacto","phone":"555-123","is_active":True}
    assert client.post(root,json=payload,headers=s).status_code==403
    made=client.post(root,json=payload,headers=a)
    assert made.status_code==201,made.text
    sid=made.json()["id"]
    assert client.get(root,headers=s).status_code==403
    assert client.get(root+"/options",headers=s).json()==[{"id":sid,"name":"Proveedor Uno"}]
    path="/api/v1/inventory/movements"
    movement={"variant_id":str(v.id),"movement_type":"IN","quantity":3,"reason":"Compra","supplier_id":sid}
    first=client.post(path,json=movement,headers={**s,"Idempotency-Key":"supplier-in"})
    assert first.status_code==201,first.text
    assert client.post(path,json={**movement,"movement_type":"OUT"},headers={**s,"Idempotency-Key":"supplier-out"}).status_code==422
    assert client.put(root+"/"+sid,json={**payload,"is_active":False},headers=a).status_code==200
    assert client.get(root+"/options",headers=s).json()==[]
    assert len(client.get(root+"/options",params={"include_inactive":True},headers=s).json())==1
    retry=client.post(path,json=movement,headers={**s,"Idempotency-Key":"supplier-in"})
    assert retry.status_code==201 and retry.json()["id"]==first.json()["id"]
    assert client.post(path,json=movement,headers={**s,"Idempotency-Key":"supplier-in-new"}).status_code in (409,422)
    hist=client.get(path,params={"supplier_id":sid},headers=s).json()
    assert len(hist)==1 and hist[0]["supplier_name"]=="Proveedor Uno"
    reports=client.get("/api/v1/reports/movements",params={"supplier_id":sid},headers=s).json()
    assert reports["metrics"]["entries"]==3
    audit="/api/v1/admin/audit-events"
    assert client.get(audit,headers=s).status_code==403
    page=client.get(audit,params={"q":"supplier","limit":1},headers=a).json()
    assert page["total"]==2 and len(page["rows"])==1
    assert page["rows"][0]["user_id"]==str(users["admin"].id)
    assert "contact@example.com" not in str(page) and "555-123" not in str(page)


def test_phase13_notification_read_state_is_per_user_and_versioned(client,db,users):
    a,s=users["admin_headers"],users["staff_headers"]
    v,b=create_variant(db,"alert")
    root="/api/v1/notifications"
    def page(headers):
        return client.get(root,headers=headers).json()
    old=page(a)["rows"][0]
    assert page(a)["unread"]==1
    ack=root+"/"+str(v.id)+"/read"
    assert client.post(ack,json={"version":old["version"]},headers=a).status_code==200
    assert page(a)["unread"]==0 and page(s)["unread"]==1
    assert client.get(root,params={"unread_only":True},headers=a).json()["rows"]==[]
    path="/api/v1/inventory/movements"
    for kind in ("IN","OUT"):
        response=client.post(path,json={"variant_id":str(v.id),"movement_type":kind,"quantity":1,"reason":"Cambio"},headers={**a,"Idempotency-Key":kind})
        assert response.status_code==201,response.text
        if kind=="IN":
            assert page(a)["total"]==0
    new=page(a)["rows"][0]
    assert page(a)["unread"]==1 and new["version"]!=old["version"]
    assert client.post(ack,json={"version":old["version"]},headers=a).status_code==409
    assert client.post(ack,json={"version":new["version"]},headers=a).status_code==200
    assert page(a)["unread"]==0
    r=client.patch("/api/v1/variants/"+str(v.id)+"/minimum-stock",json={"minimum_quantity":2},headers=a)
    assert r.status_code==200,r.text
    assert page(a)["unread"]==1


def test_phase15_version_endpoint(client):
    response = client.get("/health/version")
    assert response.status_code == 200
    assert response.json() == {"service": "modastock-api", "version": "0.15.0"}


def test_registered_accounts_start_empty_and_stay_separate(client, db, users):
    from app.demo_workspace import personal_engine
    create_variant(db)
    accounts = []
    for label in ("primera", "segunda"):
        credentials = {"email": f"{label}@example.com", "password": "registro-prueba-2026"}
        response = client.post("/api/v1/auth/register", json={**credentials, "full_name": label})
        assert response.status_code == 201
        token = client.post("/api/v1/auth/login", json=credentials).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        account = db.get(User, uuid.UUID(response.json()["id"]))
        accounts.append((account, headers))
        assert client.get("/api/v1/products", headers=headers).json() == []
        summary = client.get("/api/v1/reports/dashboard", headers=headers).json()
        assert summary["products_total"] == summary["units"] == summary["movements"] == 0
        assert client.get("/api/v1/notifications", headers=headers).json()["total"] == 0

    first, first_headers = accounts[0]
    role = db.get(Role, first.role_id)
    engine = personal_engine(db.get_bind(), first.id, role.id, role.name, first.email, first.full_name)
    with Session(engine) as private:
        private.add(Product(name="Producto propio", model_reference="PROPIO"))
        private.commit()
    assert len(client.get("/api/v1/products", headers=first_headers).json()) == 1
    assert client.get("/api/v1/products", headers=accounts[1][1]).json() == []
    assert db.query(Product).filter_by(model_reference="PROPIO").count() == 0


def test_recent_references_search_active_products_across_pages(client, db, users):
    from datetime import datetime, timedelta, timezone
    first = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for n in range(8):
        db.add(Product(name=f"Prenda {7-n}", model_reference=f"SKU-{n}",
                       created_at=first + timedelta(hours=n), is_active=n != 7))
    db.commit()
    def refs(params):
        response = client.get("/api/v1/products", params=params, headers=users["staff_headers"])
        assert response.status_code == 200
        return [r["model_reference"] for r in response.json()]
    assert refs({"order":"newest","limit":5}) == ["SKU-6","SKU-5","SKU-4","SKU-3","SKU-2"]
    assert refs({"order":"newest","offset":5}) == ["SKU-1","SKU-0"]
    assert refs({"order":"newest","q":"SKU-0"}) == ["SKU-0"]
    assert refs({"order":"newest","q":"SKU-7"}) == []
