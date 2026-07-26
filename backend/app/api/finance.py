from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.database import get_db
from app.auth import get_current_user, require_permission
from app.models import User
from app.schemas import MsgResponse, PaginatedResponse
from app.schemas.finance import PaymentCreate, AccountSummary, ReceivableOut, PayableOut
from app.api.audit import log_audit
from app.models.common import Customer, Supplier
from app.models.finance import Receivable, Payable
from app.models.freight import FreightSettlement

router = APIRouter()


@router.get("/summary", response_model=AccountSummary)
def get_summary(db: Session = Depends(get_db),
    user: User = Depends(require_permission("finance.view"))):
    total_receivable = db.query(func.coalesce(func.sum(Receivable.total_amount), 0)).filter(
        Receivable.status.in_(["unpaid", "partial", "paid"])
    ).scalar()

    total_paid = db.query(func.coalesce(func.sum(Receivable.paid_amount), 0)).filter(
        Receivable.status.in_(["partial", "paid"])
    ).scalar()
    total_paid = float(total_paid)

    total_payable = db.query(func.coalesce(func.sum(Payable.total_amount), 0)).filter(
        Payable.status.in_(["unpaid", "partial", "paid"])
    ).scalar()

    total_paid_payable = db.query(func.coalesce(func.sum(Payable.paid_amount), 0)).filter(
        Payable.status.in_(["partial", "paid"])
    ).scalar()
    total_paid_payable = float(total_paid_payable)

    balance_receivable = db.query(func.coalesce(func.sum(Receivable.balance), 0)).scalar()
    balance_receivable = float(balance_receivable)
    balance_payable = db.query(func.coalesce(func.sum(Payable.balance), 0)).scalar()
    balance_payable = float(balance_payable)

    unpaid_receivable_count = db.query(func.count(Receivable.id)).filter(
        Receivable.status.in_(["unpaid", "partial"])
    ).scalar()

    unpaid_payable_count = db.query(func.count(Payable.id)).filter(
        Payable.status.in_(["unpaid", "partial"])
    ).scalar()

    overdue_receivable = db.query(func.coalesce(func.sum(Receivable.balance), 0)).filter(
        Receivable.status.in_(["unpaid", "partial"]),
        Receivable.due_date < date.today(),
    ).scalar()
    overdue_receivable = float(overdue_receivable)

    overdue_payable = db.query(func.coalesce(func.sum(Payable.balance), 0)).filter(
        Payable.status.in_(["unpaid", "partial"]),
        Payable.due_date < date.today(),
    ).scalar()
    overdue_payable = float(overdue_payable)

    freight_cost_total = db.query(func.coalesce(func.sum(FreightSettlement.freight_cost), 0)).scalar()
    freight_cost_total = float(freight_cost_total)
    freight_tax_total = db.query(func.coalesce(func.sum(FreightSettlement.freight_tax), 0)).scalar()
    freight_tax_total = float(freight_tax_total)
    freight_total_all = db.query(func.coalesce(func.sum(FreightSettlement.freight_total), 0)).scalar()
    freight_total_all = float(freight_total_all)
    other_cost_total = db.query(func.coalesce(func.sum(FreightSettlement.other_cost), 0)).scalar()
    other_cost_total = float(other_cost_total)
    other_tax_total = db.query(func.coalesce(func.sum(FreightSettlement.other_tax), 0)).scalar()
    other_tax_total = float(other_tax_total)
    other_total_all = db.query(func.coalesce(func.sum(FreightSettlement.other_total), 0)).scalar()
    other_total_all = float(other_total_all)

    return {
        "total_receivable": float(total_receivable),
        "total_paid": total_paid,
        "balance_receivable": balance_receivable,
        "total_payable": float(total_payable),
        "total_paid_payable": total_paid_payable,
        "balance_payable": balance_payable,
        "profit": float(total_receivable) - float(total_payable) - freight_total_all - other_total_all,
        "unpaid_receivable_count": unpaid_receivable_count,
        "unpaid_payable_count": unpaid_payable_count,
        "overdue_receivable": float(overdue_receivable),
        "overdue_payable": float(overdue_payable),
        "total_freight_cost": freight_cost_total,
        "total_other_cost": other_cost_total,
        "freight_tax": freight_tax_total,
        "freight_total": freight_total_all,
        "other_tax": other_tax_total,
        "other_total": other_total_all,
    }


@router.get("/receivable")
def list_receivable(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("finance.view")),
):
    # 基础过滤条件（不含 joinedload，用于求和）
    base = db.query(Receivable)
    if keyword:
        like = f"%{keyword}%"
        cust_ids = [c.id for c in db.query(Customer.id).filter(Customer.name.ilike(like)).all()]
        base = base.filter(
            (Receivable.voucher_no.ilike(like)) | Receivable.customer_id.in_(cust_ids)
        )
    if status:
        base = base.filter(Receivable.status == status)
    if date_from:
        base = base.filter(Receivable.due_date >= date.fromisoformat(date_from))
    if date_to:
        base = base.filter(Receivable.due_date <= date.fromisoformat(date_to))

    # 合计
    from sqlalchemy import func as sa_func
    sums = base.with_entities(
        sa_func.coalesce(sa_func.sum(Receivable.total_amount), 0),
        sa_func.coalesce(sa_func.sum(Receivable.paid_amount), 0),
        sa_func.coalesce(sa_func.sum(Receivable.balance), 0),
    ).first()
    sum_total_amount = float(sums[0])
    sum_paid_amount = float(sums[1])
    sum_balance = float(sums[2])

    # 分页数据（带 joinedload）
    q = base.options(
        joinedload(Receivable.customer),
        joinedload(Receivable.sales_order),
    ).order_by(Receivable.id.desc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for r in items:
        result.append({
            "id": r.id,
            "voucher_no": r.voucher_no,
            "customer_id": r.customer_id,
            "customer_name": r.customer.name if r.customer else None,
            "order_id": r.order_id,
            "order_no": r.sales_order.order_no if r.sales_order else None,
            "total_amount": float(r.total_amount or 0),
            "paid_amount": float(r.paid_amount or 0),
            "balance": float(r.balance or 0),
            "due_date": r.due_date,
            "status": r.status,
            "remark": r.remark,
            "created_at": r.created_at,
        })
    return {"data": result, "total": total, "sum_total_amount": sum_total_amount, "sum_paid_amount": sum_paid_amount, "sum_balance": sum_balance}


@router.get("/payable")
def list_payable(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("finance.view")),
):
    base = db.query(Payable)
    if keyword:
        like = f"%{keyword}%"
        supp_ids = [s.id for s in db.query(Supplier.id).filter(Supplier.name.ilike(like)).all()]
        base = base.filter(
            (Payable.voucher_no.ilike(like)) | Payable.supplier_id.in_(supp_ids)
        )
    if status:
        base = base.filter(Payable.status == status)
    if date_from:
        base = base.filter(Payable.due_date >= date.fromisoformat(date_from))
    if date_to:
        base = base.filter(Payable.due_date <= date.fromisoformat(date_to))

    # 合计
    from sqlalchemy import func as sa_func
    sums = base.with_entities(
        sa_func.coalesce(sa_func.sum(Payable.total_amount), 0),
        sa_func.coalesce(sa_func.sum(Payable.paid_amount), 0),
        sa_func.coalesce(sa_func.sum(Payable.balance), 0),
    ).first()
    sum_total_amount = float(sums[0])
    sum_paid_amount = float(sums[1])
    sum_balance = float(sums[2])

    # 分页数据
    q = base.options(
        joinedload(Payable.supplier),
        joinedload(Payable.purchase_order),
    ).order_by(Payable.id.desc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for p in items:
        result.append({
            "id": p.id,
            "voucher_no": p.voucher_no,
            "supplier_id": p.supplier_id,
            "supplier_name": p.supplier.name if p.supplier else None,
            "order_id": p.order_id,
            "order_no": p.purchase_order.order_no if p.purchase_order else None,
            "total_amount": float(p.total_amount or 0),
            "paid_amount": float(p.paid_amount or 0),
            "balance": float(p.balance or 0),
            "due_date": p.due_date,
            "status": p.status,
            "remark": p.remark,
            "created_at": p.created_at,
        })
    return {"data": result, "total": total, "sum_total_amount": sum_total_amount, "sum_paid_amount": sum_paid_amount, "sum_balance": sum_balance}


@router.post("/receivable/{receivable_id}/pay", response_model=MsgResponse)
def pay_receivable(receivable_id: int, data: PaymentCreate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("finance.pay"))):
    item = db.query(Receivable).filter(Receivable.id == receivable_id).first()
    if not item:
        raise HTTPException(404, "应收款记录不存在")

    amount = data.amount
    if amount > float(item.balance or 0):
        raise HTTPException(400, "收款金额不能大于余额")

    item.paid_amount = float(item.paid_amount or 0) + amount
    item.balance = float(item.balance or 0) - amount
    item.status = "paid" if float(item.balance or 0) <= 0 else "partial"
    log_audit(db, user, "pay", "receivable", receivable_id, f"收款 ¥{amount:.2f}，单据 {item.voucher_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    return {"msg": "ok"}


@router.post("/payable/{payable_id}/pay", response_model=MsgResponse)
def pay_payable(payable_id: int, data: PaymentCreate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("finance.pay"))):
    item = db.query(Payable).filter(Payable.id == payable_id).first()
    if not item:
        raise HTTPException(404, "应付款记录不存在")

    amount = data.amount
    if amount > float(item.balance or 0):
        raise HTTPException(400, "付款金额不能大于余额")

    item.paid_amount = float(item.paid_amount or 0) + amount
    item.balance = float(item.balance or 0) - amount
    item.status = "paid" if float(item.balance or 0) <= 0 else "partial"
    log_audit(db, user, "pay", "payable", payable_id, f"付款 ¥{amount:.2f}，单据 {item.voucher_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    return {"msg": "ok"}
