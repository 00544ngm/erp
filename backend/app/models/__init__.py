from app.database import Base

# 确保所有模型都注册到 Base.metadata
from app.models.auth import Role, Permission, RolePermission  # noqa: F401
from app.models.common import DictEntry, Customer, Supplier  # noqa: F401
from app.models.inventory import Item, Warehouse, StockEntry  # noqa: F401
from app.models.purchase import PurchaseOrder, PurchaseOrderItem  # noqa: F401
from app.models.sale import SalesOrder, SalesOrderItem  # noqa: F401
from app.models.finance import Receivable, Payable  # noqa: F401
from app.models.audit import AuditLog  # noqa: F401
from app.models.freight import FreightSettlement  # noqa: F401


from sqlalchemy import Column, Integer, String, Boolean, DateTime, func, ForeignKey
from sqlalchemy.orm import relationship


class User(Base):
    __tablename__ = "sys_user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    display_name = Column(String(50))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")


class UserRole(Base):
    """用户角色关联"""
    __tablename__ = "sys_user_role"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("sys_user.id"), nullable=False, index=True)
    role_id = Column(Integer, ForeignKey("sys_role.id"), nullable=False, index=True)

    user = relationship("User", back_populates="roles")
    role = relationship("Role")
