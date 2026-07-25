from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel


class FreightSettlementCreate(BaseModel):
    sales_order_id: int
    freight_cost: Optional[float] = 0
    other_cost: Optional[float] = 0
    remark: Optional[str] = None


class FreightSettlementUpdate(BaseModel):
    freight_cost: Optional[float] = None
    other_cost: Optional[float] = None
    remark: Optional[str] = None


class FreightSettlementOut(BaseModel):
    id: int
    sales_order_id: int
    order_no: Optional[str] = None
    customer_name: Optional[str] = None
    order_date: Optional[date] = None
    freight_cost: float = 0
    freight_tax: float = 0
    freight_total: float = 0
    other_cost: float = 0
    other_tax: float = 0
    other_total: float = 0
    remark: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
