from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.database import engine, Base, SessionLocal
from app.auth import hash_password
from app.models import User  # noqa: F401
from app.models.common import Customer, Supplier, DictEntry  # noqa: F401
from app.models.purchase import PurchaseOrder, PurchaseOrderItem  # noqa: F401
from app.models.sale import SalesOrder, SalesOrderItem  # noqa: F401
from app.models.finance import Receivable, Payable  # noqa: F401
from app.models.inventory import Item, Warehouse, StockEntry  # noqa: F401
from app.models.auth import Role, Permission, RolePermission  # noqa: F401

Base.metadata.create_all(bind=engine)

app = FastAPI(title="强恕实业", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.on_event("startup")
def create_indexes():
    """幂等创建缺失的数据库索引"""
    indexes = [
        ("purchase_order", "ix_purchase_order_supplier_id", ["supplier_id"]),
        ("purchase_order", "ix_purchase_order_created_by", ["created_by"]),
        ("purchase_order_item", "ix_purchase_order_item_order_id", ["order_id"]),
        ("purchase_order_item", "ix_purchase_order_item_item_id", ["item_id"]),
        ("purchase_order_item", "ix_purchase_order_item_warehouse_id", ["warehouse_id"]),
        ("sales_order", "ix_sales_order_customer_id", ["customer_id"]),
        ("sales_order", "ix_sales_order_created_by", ["created_by"]),
        ("sales_order_item", "ix_sales_order_item_order_id", ["order_id"]),
        ("sales_order_item", "ix_sales_order_item_item_id", ["item_id"]),
        ("sales_order_item", "ix_sales_order_item_warehouse_id", ["warehouse_id"]),
        ("receivable", "ix_receivable_customer_id", ["customer_id"]),
        ("receivable", "ix_receivable_order_id", ["order_id"]),
        ("payable", "ix_payable_supplier_id", ["supplier_id"]),
        ("payable", "ix_payable_order_id", ["order_id"]),
        ("stock_entry", "ix_stock_entry_warehouse_id", ["warehouse_id"]),
        ("stock_entry", "ix_stock_entry_item_id", ["item_id"]),
        ("stock_entry", "ix_stock_entry_created_by", ["created_by"]),
        ("sys_role_permission", "ix_sys_role_permission_role_id", ["role_id"]),
        ("sys_role_permission", "ix_sys_role_permission_permission_id", ["permission_id"]),
        ("sys_user_role", "ix_sys_user_role_user_id", ["user_id"]),
        ("sys_user_role", "ix_sys_user_role_role_id", ["role_id"]),
    ]
    conn = engine.connect()
    for table, ix_name, cols in indexes:
        try:
            conn.execute(f'CREATE INDEX IF NOT EXISTS {ix_name} ON {table} ({",".join(cols)})')
        except Exception:
            pass  # 表可能不存在，忽略
    conn.commit()
    conn.close()


@app.on_event("startup")
def seed_data():
    """初始化系统数据"""
    db = SessionLocal()
    try:
        # 创建默认超级管理员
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

        # 创建权限列表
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
            "finance.view": "查看财务",
            "finance.pay": "收款/付款",
            "inventory.view": "查看库存/物料",
            "inventory.manage": "管理物料/仓库",
            "system.user": "用户管理",
            "system.role": "角色管理",
            "system.dict": "数据字典管理",
        }
        perm_map = {}
        for code, name in perms.items():
            p = db.query(Permission).filter(Permission.code == code).first()
            if not p:
                p = Permission(code=code, name=name)
                db.add(p)
                db.flush()
            perm_map[code] = p

        # 创建超级管理员角色
        admin_role = db.query(Role).filter(Role.code == "admin").first()
        if not admin_role:
            admin_role = Role(name="超级管理员", code="admin", description="拥有所有权限")
            db.add(admin_role)
            db.flush()
            # 给 admin 角色分配所有权限
            for p in perm_map.values():
                rp = db.query(RolePermission).filter(
                    RolePermission.role_id == admin_role.id,
                    RolePermission.permission_id == p.id,
                ).first()
                if not rp:
                    db.add(RolePermission(role_id=admin_role.id, permission_id=p.id))
            db.flush()

        # 给 admin 用户分配 admin 角色
        from app.models import UserRole
        existing_ur = db.query(UserRole).filter(
            UserRole.user_id == admin.id,
            UserRole.role_id == admin_role.id,
        ).first()
        if not existing_ur:
            db.add(UserRole(user_id=admin.id, role_id=admin_role.id))

        db.commit()
    finally:
        db.close()
