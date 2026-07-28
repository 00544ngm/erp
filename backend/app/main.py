from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api import router
from app.database import engine, Base, SessionLocal
from app.auth import hash_password
from app.models import User, UserRole  # noqa: F401
from app.models.common import Customer, Supplier, DictEntry  # noqa: F401
from app.models.purchase import PurchaseOrder, PurchaseOrderItem  # noqa: F401
from app.models.sale import SalesOrder, SalesOrderItem  # noqa: F401
from app.models.finance import Receivable, Payable  # noqa: F401
from app.models.inventory import Item, Warehouse, StockEntry  # noqa: F401
from app.models.auth import Role, Permission, RolePermission  # noqa: F401
from app.models.audit import AuditLog  # noqa: F401
from app.models.freight import FreightSettlement  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时执行 migrations + 初始化系统数据"""
    # ── migration ──
    from alembic.config import Config
    from alembic import command
    from sqlalchemy import inspect

    Base.metadata.create_all(bind=engine)
    alembic_cfg = Config("alembic.ini")
    inspector = inspect(engine)
    if "alembic_version" not in inspector.get_table_names():
        command.stamp(alembic_cfg, "head")
    else:
        command.upgrade(alembic_cfg, "head")

    # ── seed ──
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(
                username="admin",
                password_hash=hash_password("admin123"),
                display_name="系统管理员",
                is_active=True,
            )
            db.add(admin)
            db.flush()

        perms = {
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
            "freight.view": "查看费用结算",
            "freight.create": "创建费用结算",
            "freight.edit": "编辑费用结算",
            "freight.delete": "删除费用结算",
            "finance.view": "查看财务",
            "finance.pay": "收款/付款",
            "inventory.view": "查看库存/物料",
            "inventory.manage": "管理物料/仓库",
            "system.user": "用户管理",
            "system.role": "角色管理",
            "system.reset": "系统初始化",
            "system.dict": "数据字典管理",
            "auditlog.view": "查看审计日志",
        }
        perm_map = {}
        for code, name in perms.items():
            p = db.query(Permission).filter(Permission.code == code).first()
            if not p:
                p = Permission(code=code, name=name)
                db.add(p)
                db.flush()
            perm_map[code] = p

        admin_role = db.query(Role).filter(Role.code == "admin").first()
        if not admin_role:
            admin_role = Role(name="超级管理员", code="admin", description="拥有所有权限")
            db.add(admin_role)
            db.flush()

        # 确保所有权限都关联到 admin 角色（包括后续新增的权限）
        for p in perm_map.values():
            rp = db.query(RolePermission).filter(
                RolePermission.role_id == admin_role.id,
                RolePermission.permission_id == p.id,
            ).first()
            if not rp:
                db.add(RolePermission(role_id=admin_role.id, permission_id=p.id))
        db.flush()

        existing_ur = db.query(UserRole).filter(
            UserRole.user_id == admin.id,
            UserRole.role_id == admin_role.id,
        ).first()
        if not existing_ur:
            db.add(UserRole(user_id=admin.id, role_id=admin_role.id))

        db.commit()
    finally:
        db.close()

    yield


app = FastAPI(title="强恕实业", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/api/health")
def health():
    from sqlalchemy import text
    db_ok = True
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
    except Exception:
        db_ok = False
    return {"status": "ok", "database": "connected" if db_ok else "disconnected"}
