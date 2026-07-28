from pydantic import BaseModel, model_validator
from datetime import date
from typing import Optional


class SalesOrderItemBase(BaseModel):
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
    contract_no: Optional[str] = None
    remark: Optional[str] = None
    item_name: Optional[str] = None
    item_spec: Optional[str] = None
    item_category: Optional[str] = None
    item_material: Optional[str] = None
    item_origin: Optional[str] = None
    item_standard: Optional[str] = None
    item_theoretical_weight: Optional[float] = None


class SalesOrderItemCreate(SalesOrderItemBase):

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


class SalesOrderItemOut(SalesOrderItemBase):
    id: int
    order_id: int

    model_config = {"from_attributes": True}


class SalesOrderCreate(BaseModel):
    customer_id: int
    order_date: date
    delivery_date: Optional[date] = None
    purchase_order_id: Optional[int] = None
    processing_fee: Optional[float] = None
    remark: Optional[str] = None
    items: list[SalesOrderItemCreate]


class SalesOrderOut(BaseModel):
    id: int
    order_no: str
    customer_id: int
    order_date: date
    purchase_order_id: Optional[int] = None
    processing_fee: Optional[float] = None
    status: str
    total_amount: float
    remark: Optional[str] = None
    items: list[SalesOrderItemOut] = []

    model_config = {"from_attributes": True}


# ── 完整单据返回（含 customer_name 等展示字段） ─────────

class SalesOrderItemFullOut(SalesOrderItemBase):
    id: int
    order_id: int
    warehouse_name: Optional[str] = None


class SalesOrderFullOut(BaseModel):
    id: int
    order_no: str
    customer_id: int
    customer_name: Optional[str] = None
    customer_address: Optional[str] = None
    customer_phone: Optional[str] = None
    order_date: date
    delivery_date: Optional[date] = None
    purchase_order_id: Optional[int] = None
    processing_fee: Optional[float] = None
    status: str
    total_amount: Optional[float] = None
    remark: Optional[str] = None
    items: list[SalesOrderItemFullOut] = []


class ImportPreviewResponse(BaseModel):
    data: list[dict]
    total: int
