from sqlalchemy import Column, Integer, String, Date, DateTime, Numeric, ForeignKey, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class Receivable(Base):
    """应收款"""
    __tablename__ = "receivable"

    id = Column(Integer, primary_key=True, autoincrement=True)
    voucher_no = Column(String(50), unique=True, comment="单据号")
    customer_id = Column(Integer, ForeignKey("customer.id"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("sales_order.id"), index=True, comment="关联销售单")
    total_amount = Column(Numeric(12, 2), nullable=False, comment="应收金额(元)")
    paid_amount = Column(Numeric(12, 2), default=0, comment="已收金额(元)")
    balance = Column(Numeric(12, 2), comment="余额(元)")
    due_date = Column(Date, comment="到期日")
    status = Column(String(20), default="unpaid", comment="状态: unpaid/partial/paid")
    remark = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    customer = relationship("Customer")
    sales_order = relationship("SalesOrder")


class Payable(Base):
    """应付款"""
    __tablename__ = "payable"

    id = Column(Integer, primary_key=True, autoincrement=True)
    voucher_no = Column(String(50), unique=True, comment="单据号")
    supplier_id = Column(Integer, ForeignKey("supplier.id"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("purchase_order.id"), index=True, comment="关联采购单")
    total_amount = Column(Numeric(12, 2), nullable=False, comment="应付金额(元)")
    paid_amount = Column(Numeric(12, 2), default=0, comment="已付金额(元)")
    balance = Column(Numeric(12, 2), comment="余额(元)")
    due_date = Column(Date, comment="到期日")
    status = Column(String(20), default="unpaid", comment="状态: unpaid/partial/paid")
    remark = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    supplier = relationship("Supplier")
    purchase_order = relationship("PurchaseOrder")
