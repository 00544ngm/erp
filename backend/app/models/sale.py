from sqlalchemy import Column, Integer, String, Date, DateTime, Float, Numeric, ForeignKey, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class SalesOrder(Base):
    __tablename__ = "sales_order"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_no = Column(String(50), unique=True, nullable=False, comment="销售单号")
    customer_id = Column(Integer, ForeignKey("customer.id"), nullable=False, index=True)
    order_date = Column(Date, nullable=False, comment="销售日期")
    delivery_date = Column(Date, comment="预计交货日期")
    status = Column(String(20), default="draft", comment="状态: draft/confirmed/delivered/cancelled")
    total_amount = Column(Numeric(12, 2), default=0, comment="含税总金额")
    purchase_order_id = Column(Integer, ForeignKey("purchase_order.id"), index=True, nullable=True, comment="关联采购单ID")
    processing_fee = Column(Numeric(12, 2), default=0, comment="加工费")
    remark = Column(Text, comment="备注")
    created_by = Column(Integer, ForeignKey("sys_user.id"), index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    customer = relationship("Customer")
    purchase_order = relationship("PurchaseOrder", backref="sales_orders")
    items = relationship("SalesOrderItem", back_populates="order", cascade="all, delete-orphan")


class SalesOrderItem(Base):
    """销售单明细（对应Excel 23个字段）"""
    __tablename__ = "sales_order_item"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("sales_order.id"), nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("item.id"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouse.id"), index=True, comment="仓库")
    package_no = Column(String(100), comment="卡号/捆包号")
    actual_weight = Column(Float, comment="实际单重(kg)")
    quantity = Column(Float, nullable=False, comment="数量")
    unit = Column(String(10), nullable=False, comment="数量单位")
    pricing_standard = Column(String(20), comment="计价标准: 过磅/理计")
    total_weight = Column(Float, comment="总重量(kg)")
    taxed_unit_price = Column(Numeric(12, 2), comment="含税单价(元/kg)")
    taxed_amount = Column(Numeric(12, 2), comment="含税金额")
    untaxed_unit_price = Column(Numeric(12, 2), comment="不含税单价(元/kg)")
    untaxed_amount = Column(Numeric(12, 2), comment="不含税金额")
    tax_amount = Column(Numeric(12, 2), comment="税额")
    contract_no = Column(String(100), comment="合同号")
    remark = Column(Text, comment="备注")
    # 覆盖物料主数据字段（允许订单级自定义）
    item_name = Column(String(100), comment="品名")
    item_spec = Column(String(100), comment="规格")
    item_category = Column(String(50), comment="类别")
    item_material = Column(String(50), comment="材质")
    item_origin = Column(String(50), comment="产地")
    item_standard = Column(String(100), comment="标准")
    item_theoretical_weight = Column(Float, comment="理计单重(kg)")

    order = relationship("SalesOrder", back_populates="items")
    item = relationship("Item")
    warehouse = relationship("Warehouse")
