from pydantic import BaseModel, Field


class AccountSummary(BaseModel):
    total_receivable: float = 0
    total_paid: float = 0
    balance_receivable: float = 0
    total_payable: float = 0
    total_paid_payable: float = 0
    balance_payable: float = 0
    profit: float = 0


class PaymentCreate(BaseModel):
    amount: float = Field(..., gt=0, description="付款/收款金额")
