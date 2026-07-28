from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ItemCreate(BaseModel):
    code: str
    name: str
    category: Optional[str] = None
    spec: Optional[str] = None
    material: Optional[str] = None
    origin: Optional[str] = None
    standard: Optional[str] = None
    theoretical_weight: Optional[float] = None
    unit: str
    min_stock: Optional[float] = None


class ItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    spec: Optional[str] = None
    material: Optional[str] = None
    origin: Optional[str] = None
    standard: Optional[str] = None
    theoretical_weight: Optional[float] = None
    unit: Optional[str] = None
    min_stock: Optional[float] = None
    is_active: Optional[bool] = None
    remark: Optional[str] = None


class ItemOut(ItemCreate):
    id: int
    is_active: bool
    remark: Optional[str] = None

    model_config = {"from_attributes": True}


class WarehouseCreate(BaseModel):
    code: str
    name: str
    address: Optional[str] = None


class WarehouseUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None


class WarehouseOut(WarehouseCreate):
    id: int
    is_active: bool

    model_config = {"from_attributes": True}


class StockEntryCreate(BaseModel):
    entry_type: str
    warehouse_id: int
    item_id: int
    quantity: float
    unit: str
    ref_order_type: Optional[str] = None
    ref_order_id: Optional[int] = None
    remark: Optional[str] = None


class StockItemOut(BaseModel):
    item_id: int
    item_code: str
    item_name: str
    item_spec: Optional[str] = None
    item_category: Optional[str] = None
    item_material: Optional[str] = None
    warehouse_id: int
    warehouse_name: str
    quantity: float
    unit: str
    min_stock: Optional[float] = None
    stock_warning: bool = False


class StockTransactionOut(BaseModel):
    id: int
    entry_no: str
    entry_type: str
    warehouse_id: int
    warehouse_name: Optional[str] = None
    item_id: int
    item_name: Optional[str] = None
    item_code: Optional[str] = None
    quantity: float
    unit: str
    ref_order_type: Optional[str] = None
    ref_order_id: Optional[int] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
