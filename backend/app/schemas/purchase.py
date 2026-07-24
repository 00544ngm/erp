from pydantic import BaseModel
from datetime import date
from typing import Optional


class PurchaseOrderItemCreate(BaseModel):
    item_id: Optional[int] = None
    warehouse_id: Optional[int] = None
    package_no: Optional[str] = None
    actual_weight: Optional[float] = None
    quantity: float
    unit: str
    pricing_standard: Optional[str] = None
    total_weight: Optional[float] = None
    taxed_unit_price: Optional[float] = None
    taxed_amount: Optional[float] = None
    untaxed_unit_price: Optional[float] = None
    untaxed_amount: Optional[float] = None
    tax_amount: Optional[float] = None
    non_tax_amount: Optional[float] = None
    contract_no: Optional[str] = None
    remark: Optional[str] = None
    item_name: Optional[str] = None
    item_spec: Optional[str] = None
    item_category: Optional[str] = None
    item_material: Optional[str] = None
    item_origin: Optional[str] = None
    item_standard: Optional[str] = None
    item_theoretical_weight: Optional[float] = None


class PurchaseOrderItemOut(PurchaseOrderItemCreate):
    id: int
    order_id: int

    model_config = {"from_attributes": True}


class PurchaseOrderCreate(BaseModel):
    supplier_id: int
    order_date: date
    expected_date: Optional[date] = None
    remark: Optional[str] = None
    items: list[PurchaseOrderItemCreate]


class PurchaseOrderOut(BaseModel):
    id: int
    order_no: str
    supplier_id: int
    order_date: date
    status: str
    total_amount: float
    remark: Optional[str] = None
    items: list[PurchaseOrderItemOut] = []

    model_config = {"from_attributes": True}
