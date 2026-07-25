"""pytest fixtures: 使用 SQLite 文件数据库进行测试"""

import tempfile, os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.auth import hash_password, create_access_token
from app.models import User, UserRole
from app.models.auth import Role, Permission, RolePermission

# ─── 使用文件数据库而非 :memory: ──────────────────────────────
# 原因：SQLite :memory: 每个连接单独一个实例，TestClient 跨线程时
# 会看到空的数据库。文件数据库确保所有连接共享同一数据。
_db_path = os.path.join(tempfile.gettempdir(), f"erp_test_{os.getpid()}.db")
engine = create_engine(f"sqlite:///{_db_path}", connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    """每个测试前重建表结构"""
    Base.metadata.create_all(bind=engine)
    yield
    # 清理所有数据（保留表结构）
    with engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()


@pytest.fixture
def db():
    """提供测试数据库会话"""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    """提供测试 HTTP 客户端"""
    app.router.on_startup.clear()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ─── 权限 & 角色 ─────────────────────────────────────────────

@pytest.fixture
def permissions(db):
    """创建所有权限"""
    perm_map = {}
    for code, name in {
        "purchase.view": "查看采购单",
        "purchase.create": "创建采购单",
        "purchase.edit": "编辑采购单",
        "purchase.delete": "删除采购单",
        "purchase.confirm": "确认/入库采购单",
        "sale.view": "查看销售单",
        "sale.create": "创建销售单",
        "sale.edit": "编辑销售单",
        "sale.delete": "删除销售单",
        "sale.confirm": "确认/发货销售单",
        "finance.view": "查看财务",
        "finance.pay": "收款/付款",
        "inventory.view": "查看库存/物料",
        "inventory.manage": "管理物料/仓库",
        "freight.view": "查看费用结算",
        "freight.create": "创建费用结算",
        "freight.edit": "编辑费用结算",
        "freight.delete": "删除费用结算",
        "system.user": "用户管理",
        "system.role": "角色管理",
        "system.dict": "数据字典管理",
        "auditlog.view": "查看审计日志",
    }.items():
        p = Permission(code=code, name=name)
        db.add(p)
        perm_map[code] = p
    db.flush()
    return perm_map


@pytest.fixture
def admin_role(db, permissions):
    """创建超级管理员角色并分配所有权限"""
    role = Role(name="超级管理员", code="admin", description="拥有所有权限")
    db.add(role)
    db.flush()
    for p in permissions.values():
        db.add(RolePermission(role_id=role.id, permission_id=p.id))
    db.flush()
    return role


@pytest.fixture
def admin_user(db, admin_role):
    """创建 admin 用户并分配 admin 角色"""
    user = User(
        username="admin",
        password_hash=hash_password("admin123"),
        display_name="系统管理员",
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=admin_role.id))
    db.commit()
    return user


@pytest.fixture
def admin_headers(client, admin_user):
    """admin 用户的认证请求头"""
    token = create_access_token(data={"sub": str(admin_user.id)})
    return {"Authorization": f"Bearer {token}"}
