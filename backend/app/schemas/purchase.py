from pydantic import BaseModel, model_validator
from datetime import date
from typing import Optional


class PurchaseOrderItemBase(BaseModel):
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


class PurchaseOrderItemCreate(PurchaseOrderItemBase):

    @model_validator(mode="after")
    def validate_amounts(self):
        if self.taxed_amount is not None and self.total_weight is not None and self.taxed_unit_price is not None:
            expected = round(self.taxed_unit_price * self.total_weight, 2)
            if abs(self.taxed_amount - expected) > 0.05:
                raise ValueError(f"含税金额 {self.taxed_amount} 与 含税单价×重量 {expected} 不一致")
        if self.taxed_amount is not None and self.untaxed_amount is not None and self.tax_amount is not None:
            expected_total = round(self.untaxed_amount + self.tax_amount, 2)
            if abs(self.taxed_amount - expected_total) > 0.05:
                raise ValueError(f"含税金额 {self.taxed_amount} 与 不含税金额+税额 {expected_total} 不一致")
        return self


class PurchaseOrderItemOut(PurchaseOrderItemBase):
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


# ── 完整单据返回（含 supplier_name 等展示字段） ─────────

class PurchaseOrderItemFullOut(PurchaseOrderItemBase):
    id: int
    order_id: int
    warehouse_name: Optional[str] = None


class PurchaseOrderFullOut(BaseModel):
    id: int
    order_no: str
    supplier_id: int
    supplier_name: Optional[str] = None
    order_date: date
    expected_date: Optional[date] = None
    status: str
    total_amount: Optional[float] = None
    remark: Optional[str] = None
    items: list[PurchaseOrderItemFullOut] = []


class ImportPreviewResponse(BaseModel):
    data: list[dict]
    total: int
