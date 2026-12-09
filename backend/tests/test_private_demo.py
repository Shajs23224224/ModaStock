from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app import db_session, seed_demo as seed
from app.db_base import Base
from app.db_session import get_db
from app.demo_workspace import demo_engine
from app.main import app
from app.models import InventoryBalance, InventoryMovement, Product, Role, User
from app.security import create_access_token


def test_demo_isolation_and_repeat_seed(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'shop.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(db_session, "_engine", engine)
    monkeypatch.setattr(db_session, "_factory", factory)
    monkeypatch.setattr(seed, "DEMO_PASSWORD", "demo-password-for-tests")
    with factory.begin() as db:
        manager = Role(name="MANAGER")
        db.add(manager)
        db.flush()
        owner = User(email="shop@example.test", full_name="Shop", role_id=manager.id, password_hash="unused")
        db.add_all([owner, Product(name="Prenda compartida", model_reference="SHOP-1")])

    seed.seed_demo()
    with factory() as db:
        demo = db.scalar(select(User).where(User.private_demo.is_(True)))
        assert db.scalar(select(func.count(Product.id))) == 1
    demo_db = demo_engine(demo.id)
    with Session(demo_db) as db:
        moves = db.scalar(select(func.count(InventoryMovement.id)))
        balance = db.scalars(select(InventoryBalance).where(InventoryBalance.quantity > 5)).first()
        balance.minimum_quantity = 4
        balance_id = balance.id
        variant = str(balance.variant_id)
        db.commit()

    seed.seed_demo()
    with Session(demo_db) as db:
        assert db.scalar(select(func.count(InventoryMovement.id))) == moves
        assert db.scalar(select(func.count(Product.id))) == 76
        assert db.scalar(select(func.count(InventoryBalance.id))) == 809
        assert db.get(InventoryBalance, balance_id).minimum_quantity == 4

    def primary_session():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = primary_session
    try:
        with TestClient(app) as client:
            def read(path, user):
                return client.get("/api/v1/" + path, headers={
                    "Authorization": "Bearer " + create_access_token(str(user.id), "MANAGER")
                })
            for account, total, matches in [(demo, 76, True), (owner, 1, False)]:
                assert read("reports/dashboard", account).json()["products_total"] == total
                assert bool(read("reports/stock?q=DEMO-TS-01", account).json()["rows"]) == matches
                assert bool(read("products?q=SHOP-1", account).json()) != matches
                assert read("variants/" + variant + "/stock", account).status_code == (200 if matches else 404)
    finally:
        app.dependency_overrides.pop(get_db)
        demo_db.dispose()
        demo_engine.cache_clear()
        engine.dispose()
