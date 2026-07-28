from sqlalchemy import Column, Integer, String, Float, DateTime, func, Text, Boolean, ForeignKey, Index
from sqlalchemy.orm import relationship

from app.database import Base


class Item(Base):
    """物料/商品（钢材）"""
    __tablename__ = "item"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False, comment="物料编码")
    name = Column(String(100), nullable=False, comment="品名")
    category = Column(String(50), comment="类别: 板材/管材/型材/建材")
    spec = Column(String(100), comment="规格")
    material = Column(String(50), comment="材质")
    origin = Column(String(50), comment="产地")
    standard = Column(String(100), comment="标准")
    theoretical_weight = Column(Float, comment="理计单重(kg)")
    unit = Column(String(10), nullable=False, comment="默认单位")
    min_stock = Column(Float, default=0, comment="最低库存预警值")
    is_active = Column(Boolean, default=True)
    remark = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Warehouse(Base):
    """仓库"""
    __tablename__ = "warehouse"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    address = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class StockEntry(Base):
    """库存事务（入库/出库/盘点）"""
    __tablename__ = "stock_entry"

    __table_args__ = (
        Index('ix_stock_entry_ref_order', 'ref_order_type', 'ref_order_id'),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    entry_no = Column(String(50), unique=True, nullable=False)
    entry_type = Column(String(20), nullable=False, comment="类型: inbound/outbound/inventory")
    warehouse_id = Column(Integer, ForeignKey("warehouse.id"), nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("item.id"), nullable=False, index=True)
    quantity = Column(Float, nullable=False)
    unit = Column(String(10), nullable=False)
    ref_order_type = Column(String(20), comment="关联单据类型: purchase/sale")
    ref_order_id = Column(Integer, comment="关联单据ID")
    remark = Column(Text)
    created_by = Column(Integer, ForeignKey("sys_user.id"), index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    warehouse = relationship("Warehouse")
    item = relationship("Item")
