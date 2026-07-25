from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field


class AccountSummary(BaseModel):
    total_receivable: float = 0
    total_paid: float = 0
    balance_receivable: float = 0
    total_payable: float = 0
    total_paid_payable: float = 0
    balance_payable: float = 0
    profit: float = 0
    total_freight_cost: float = 0
    total_other_cost: float = 0
    freight_tax: float = 0
    freight_total: float = 0
    other_tax: float = 0
    other_total: float = 0
    unpaid_receivable_count: int = 0
    unpaid_payable_count: int = 0
    overdue_receivable: float = 0
    overdue_payable: float = 0


class PaymentCreate(BaseModel):
    amount: float = Field(..., gt=0, description="付款/收款金额")


class ReceivableOut(BaseModel):
    id: int
    voucher_no: str
    customer_id: int
    customer_name: Optional[str] = None
    order_id: Optional[int] = None
    order_no: Optional[str] = None
    total_amount: float
    paid_amount: float
    balance: float
    due_date: date
    status: str
    remark: Optional[str] = None
    created_at: Optional[datetime] = None


class PayableOut(BaseModel):
    id: int
    voucher_no: str
    supplier_id: int
    supplier_name: Optional[str] = None
    order_id: Optional[int] = None
    order_no: Optional[str] = None
    total_amount: float
    paid_amount: float
    balance: float
    due_date: date
    status: str
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
