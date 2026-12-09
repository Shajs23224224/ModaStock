import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db_base import Base
from app.inventory import register_movement
from app.models import (
    Color,
    InventoryBalance,
    InventoryMovement,
    Product,
    ProductVariant,
    Role,
    Size,
    User,
)
from app.schemas import MovementCreate


@pytest.fixture()
def postgres_engine():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is required for PostgreSQL integration tests")
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_postgresql_readiness_and_schema_round_trip(postgres_engine):
    from fastapi.testclient import TestClient

    from app.db_session import get_db
    from app.main import app

    factory = sessionmaker(bind=postgres_engine, expire_on_commit=False)

    def override_get_db():
        session = factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/health/ready")
        assert response.status_code == 200
        assert response.json() == {
            "status": "ready",
            "service": "modastock-api",
            "database": "ok",
        }
        assert postgres_engine.dialect.name == "postgresql"
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_postgresql_concurrent_sales_cannot_create_negative_stock(postgres_engine):
    factory = sessionmaker(bind=postgres_engine, expire_on_commit=False)
    with factory() as setup:
        role = Role(name="STAFF")
        setup.add(role)
        setup.flush()
        user = User(
            role_id=role.id,
            email="concurrency-staff@example.com",
            password_hash="test-only",
            full_name="Concurrency Test",
        )
        product = Product(name="Concurrent shirt", model_reference="CONC-001")
        size = Size(name="M-CONC")
        color = Color(name="Blue-CONC", hex_code="#0000FF")
        setup.add_all([user, product, size, color])
        setup.flush()
        variant = ProductVariant(
            product_id=product.id,
            size_id=size.id,
            color_id=color.id,
            sku="CONC-001-M-BLUE",
        )
        setup.add(variant)
        setup.flush()
        balance = InventoryBalance(variant_id=variant.id, quantity=10)
        setup.add(balance)
        setup.commit()
        variant_id, user_id, balance_id = variant.id, user.id, balance.id

    barrier = Barrier(2)

    def sell(key):
        with factory() as session:
            barrier.wait(timeout=10)
            try:
                register_movement(
                    session,
                    MovementCreate(
                        variant_id=variant_id,
                        movement_type="OUT",
                        quantity=7,
                        reason="Concurrent sale",
                    ),
                    user_id,
                    key,
                )
                return "success"
            except HTTPException as error:
                assert error.status_code == 409
                return "insufficient_stock"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(sell, ["parallel-sale-1", "parallel-sale-2"]))

    assert outcomes.count("success") == 1
    assert outcomes.count("insufficient_stock") == 1
    with factory() as verify:
        final_balance = verify.get(InventoryBalance, balance_id)
        movements = verify.scalars(
            select(InventoryMovement).where(InventoryMovement.variant_id == variant_id)
        ).all()
        assert final_balance.quantity == 3
        assert len(movements) == 1


def test_postgresql_concurrent_idempotent_count_and_stale_guard(postgres_engine):
    factory = sessionmaker(bind=postgres_engine, expire_on_commit=False)
    with factory() as setup:
        role = Role(name="MANAGER")
        setup.add(role)
        setup.flush()
        user = User(role_id=role.id,email="counts@example.com",password_hash="test-only",full_name="Count Test")
        product = Product(name="Count shirt",model_reference="COUNT-001")
        size = Size(name="M-COUNT")
        color = Color(name="Blue-COUNT")
        setup.add_all([user,product,size,color]);setup.flush()
        variant = ProductVariant(product_id=product.id,size_id=size.id,color_id=color.id,sku="COUNT-001-M")
        setup.add(variant);setup.flush()
        balance=InventoryBalance(variant_id=variant.id,quantity=10)
        setup.add(balance);setup.commit()
        variant_id,user_id,balance_id=variant.id,user.id,balance.id

    initial=MovementCreate(variant_id=variant_id,movement_type="ADJUSTMENT",adjustment_direction="DECREASE",quantity=2,expected_stock=10,reason="Physical count")
    barrier=Barrier(2)
    def retry(_):
        with factory() as session:
            barrier.wait(timeout=10)
            return register_movement(session,initial,user_id,"physical-count").id
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second=list(pool.map(retry,[1,2]))
    assert first==second
    with factory() as session:
        assert session.get(InventoryBalance,balance_id).quantity==8
        with pytest.raises(HTTPException) as error:
            register_movement(session,initial,user_id,"stale-count")
        assert error.value.status_code==409
        assert len(session.scalars(select(InventoryMovement).where(InventoryMovement.variant_id==variant_id)).all())==1


def test_postgresql_reports_and_notifications(postgres_engine):
    from fastapi.testclient import TestClient
    from app.db_session import get_db
    from app.main import app
    from app.security import create_access_token

    factory=sessionmaker(bind=postgres_engine,expire_on_commit=False)
    with factory() as db:
        role=Role(name="ADMIN")
        db.add(role)
        db.flush()
        user=User(role_id=role.id,email="report@example.com",password_hash="test-only",full_name="Report User")
        product=Product(name="Report product",model_reference="PG-REPORT")
        size,color=Size(name="PG-M"),Color(name="PG-Blue")
        db.add_all([user,product,size,color])
        db.flush()
        variant=ProductVariant(product_id=product.id,size_id=size.id,color_id=color.id,sku="PG-REPORT-M")
        db.add(variant)
        db.flush()
        db.add(InventoryBalance(variant_id=variant.id,quantity=0,minimum_quantity=2))
        db.commit()
        headers={"Authorization":f"Bearer {create_access_token(str(user.id),'ADMIN')}"}
        vid=str(variant.id)

    def override():
        with factory() as db:
            yield db
    app.dependency_overrides[get_db]=override
    try:
        with TestClient(app) as client:
            base="/api/v1"
            r=client.get(base+"/notifications",headers=headers)
            assert r.status_code==200,r.text
            alert=r.json()["rows"][0]
            assert client.post(base+"/notifications/"+vid+"/read",json={"version":alert["version"]},headers=headers).status_code==200
            assert client.get(base+"/notifications",headers=headers).json()["unread"]==0
            r=client.post(base+"/inventory/movements",json={"variant_id":vid,"movement_type":"IN","quantity":1,"reason":"Compra"},headers={**headers,"Idempotency-Key":"pg-report"})
            assert r.status_code==201,r.text
            assert client.get(base+"/notifications",headers=headers).json()["unread"]==1
            r=client.get(base+"/reports/dashboard",headers=headers)
            assert r.status_code==200,r.text
            assert r.json()["units"]==1 and sum(d["entries"] for d in r.json()["trend"])==1
            r=client.get(base+"/reports/movements",headers=headers)
            assert r.status_code==200 and r.json()["metrics"]["net"]==1
    finally:
        app.dependency_overrides.pop(get_db,None)
