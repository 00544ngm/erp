from sqlalchemy import Column, Integer, String, Date, DateTime, Float, Numeric, ForeignKey, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class FreightSettlement(Base):
    """费用结算：销售完成后记录运费和其他费用"""
    __tablename__ = "freight_settlement"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sales_order_id = Column(Integer, ForeignKey("sales_order.id"), nullable=False, unique=True, index=True)
    freight_cost = Column(Numeric(12, 2), default=0, comment="运费（税前）")
    freight_tax = Column(Numeric(12, 2), default=0, comment="运费税额")
    freight_total = Column(Numeric(12, 2), default=0, comment="运费（含税）")
    other_cost = Column(Numeric(12, 2), default=0, comment="其他费用（税前）")
    other_tax = Column(Numeric(12, 2), default=0, comment="其他费用税额")
    other_total = Column(Numeric(12, 2), default=0, comment="其他费用（含税）")
    remark = Column(Text, comment="备注")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    sales_order = relationship("SalesOrder")
