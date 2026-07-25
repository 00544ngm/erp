from sqlalchemy import Column, Integer, String, DateTime, Text, func

from app.database import Base


class AuditLog(Base):
    """操作审计日志"""
    __tablename__ = "sys_audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    username = Column(String(50), nullable=False)
    action = Column(String(50), nullable=False, comment="操作: create/update/delete/confirm/receive/deliver/pay")
    resource_type = Column(String(50), nullable=False, comment="资源类型: purchase_order/sales_order/receivable/payable/user/role")
    resource_id = Column(Integer, nullable=True, comment="资源ID")
    detail = Column(Text, comment="操作详情")
    ip_address = Column(String(50))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
