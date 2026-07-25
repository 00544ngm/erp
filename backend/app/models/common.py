from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, func

from app.database import Base


class DictEntry(Base):
    """数据字典"""
    __tablename__ = "dict_entry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dict_type = Column(String(50), nullable=False, comment="字典类型: material/origin/standard/category/unit/spec/item_name")
    label = Column(String(100), nullable=False, comment="显示值")
    sort_order = Column(Integer, default=0, comment="排序号")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Customer(Base):
    __tablename__ = "customer"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False, comment="客户编码")
    name = Column(String(100), nullable=False, comment="客户名称")
    contact_person = Column(String(50), comment="联系人")
    contact_phone = Column(String(20), comment="联系电话")
    address = Column(String(255), comment="地址")
    tax_id = Column(String(50), comment="税号")
    credit_limit = Column(Numeric(12, 2), default=0, comment="信用额度(元)")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Supplier(Base):
    __tablename__ = "supplier"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False, comment="供应商编码")
    name = Column(String(100), nullable=False, comment="供应商名称")
    contact_person = Column(String(50), comment="联系人")
    contact_phone = Column(String(20), comment="联系电话")
    address = Column(String(255), comment="地址")
    tax_id = Column(String(50), comment="税号")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
