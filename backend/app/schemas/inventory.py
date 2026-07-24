from pydantic import BaseModel
from typing import Optional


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


class ItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    spec: Optional[str] = None
    material: Optional[str] = None
    origin: Optional[str] = None
    standard: Optional[str] = None
    theoretical_weight: Optional[float] = None
    unit: Optional[str] = None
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
