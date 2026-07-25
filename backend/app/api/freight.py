from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session, joinedload, contains_eager
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from typing import Optional

from app.database import get_db
from app.auth import get_current_user, require_permission
from app.models import User
from app.models.sale import SalesOrder
from app.models.freight import FreightSettlement
from app.schemas import MsgResponse, PaginatedResponse
from app.schemas.freight import FreightSettlementCreate, FreightSettlementUpdate, FreightSettlementOut
from app.api.audit import log_audit

router = APIRouter()

TAX_RATE = 0.09


def _calc(freight_cost: float, other_cost: float) -> dict:
    return {
        "freight_tax": round(freight_cost * TAX_RATE, 2),
        "freight_total": round(freight_cost * (1 + TAX_RATE), 2),
        "other_tax": round(other_cost * TAX_RATE, 2),
        "other_total": round(other_cost * (1 + TAX_RATE), 2),
    }


def _format(s: FreightSettlement) -> dict:
    so = s.sales_order
    customer_name = so.customer.name if so and so.customer else None
    return {
        "id": s.id,
        "sales_order_id": s.sales_order_id,
        "order_no": so.order_no if so else None,
        "customer_name": customer_name,
        "order_date": so.order_date if so else None,
        "freight_cost": float(s.freight_cost or 0),
        "freight_tax": float(s.freight_tax or 0),
        "freight_total": float(s.freight_total or 0),
        "other_cost": float(s.other_cost or 0),
        "other_tax": float(s.other_tax or 0),
        "other_total": float(s.other_total or 0),
        "remark": s.remark,
        "created_at": s.created_at,
    }


@router.get("/settlements", response_model=PaginatedResponse[FreightSettlementOut])
def list_settlements(
    keyword: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(FreightSettlement)\
        .join(FreightSettlement.sales_order)\
        .join(SalesOrder.customer)\
        .options(
            contains_eager(FreightSettlement.sales_order)
            .contains_eager(SalesOrder.customer),
        )

    if keyword:
        like = f"%{keyword}%"
        query = query.filter(SalesOrder.order_no.ilike(like))

    query = query.order_by(FreightSettlement.id.desc())
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"data": [_format(s) for s in items], "total": total}


@router.get("/settlements/{settlement_id}", response_model=FreightSettlementOut)
def get_settlement(settlement_id: int, db: Session = Depends(get_db),
    user: User = Depends(get_current_user)):
    s = db.query(FreightSettlement).options(
        joinedload(FreightSettlement.sales_order).joinedload(SalesOrder.customer),
    ).filter(FreightSettlement.id == settlement_id).first()
    if not s:
        raise HTTPException(404, "结算记录不存在")
    return _format(s)


@router.post("/settlements", response_model=FreightSettlementOut)
def create_settlement(data: FreightSettlementCreate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("freight.create"))):
    so = db.query(SalesOrder).filter(SalesOrder.id == data.sales_order_id).first()
    if not so:
        raise HTTPException(404, "销售订单不存在")
    if so.status != "delivered":
        raise HTTPException(400, "只能结算已发货的销售订单")
    exists = db.query(FreightSettlement).filter(
        FreightSettlement.sales_order_id == data.sales_order_id
    ).first()
    if exists:
        raise HTTPException(400, "该订单已结算，不能重复结算")

    freight_cost = data.freight_cost or 0
    other_cost = data.other_cost or 0
    tax = _calc(freight_cost, other_cost)

    s = FreightSettlement(
        sales_order_id=data.sales_order_id,
        freight_cost=freight_cost,
        other_cost=other_cost,
        freight_tax=tax["freight_tax"],
        freight_total=tax["freight_total"],
        other_tax=tax["other_tax"],
        other_total=tax["other_total"],
        remark=data.remark,
    )
    db.add(s)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "该订单已结算，不能重复结算")
    log_audit(db, user, "create", "freight_settlement", s.id,
              f"创建费用结算 订单#{data.sales_order_id}",
              ip_address=request.client.host if request.client else None)
    db.commit()
    db.refresh(s, ["sales_order"])
    return _format(s)


@router.put("/settlements/{settlement_id}", response_model=FreightSettlementOut)
def update_settlement(settlement_id: int, data: FreightSettlementUpdate,
    request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("freight.edit"))):
    s = db.query(FreightSettlement).options(
        joinedload(FreightSettlement.sales_order).joinedload(SalesOrder.customer),
    ).filter(FreightSettlement.id == settlement_id).first()
    if not s:
        raise HTTPException(404, "结算记录不存在")

    if data.freight_cost is not None or data.other_cost is not None:
        freight_cost = data.freight_cost if data.freight_cost is not None else float(s.freight_cost or 0)
        other_cost = data.other_cost if data.other_cost is not None else float(s.other_cost or 0)
        tax = _calc(freight_cost, other_cost)
        s.freight_cost = freight_cost
        s.other_cost = other_cost
        s.freight_tax = tax["freight_tax"]
        s.freight_total = tax["freight_total"]
        s.other_tax = tax["other_tax"]
        s.other_total = tax["other_total"]
    if data.remark is not None:
        s.remark = data.remark
    log_audit(db, user, "update", "freight_settlement", settlement_id, "编辑费用结算",
              ip_address=request.client.host if request.client else None)
    db.commit()
    return _format(s)


@router.delete("/settlements/{settlement_id}", response_model=MsgResponse)
def delete_settlement(settlement_id: int, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("freight.delete"))):
    s = db.query(FreightSettlement).filter(FreightSettlement.id == settlement_id).first()
    if not s:
        raise HTTPException(404, "结算记录不存在")
    db.delete(s)
    log_audit(db, user, "delete", "freight_settlement", settlement_id, "删除费用结算",
              ip_address=request.client.host if request.client else None)
    db.commit()
    return {"msg": "ok"}


@router.get("/available-orders")
def list_available_orders(db: Session = Depends(get_db),
    user: User = Depends(get_current_user)):
    """获取已发货且尚未结算的销售订单"""
    from sqlalchemy import select
    settled_subq = select(FreightSettlement.sales_order_id)

    orders = db.query(SalesOrder).options(
        joinedload(SalesOrder.customer),
    ).filter(
        SalesOrder.status == "delivered",
        ~SalesOrder.id.in_(settled_subq),
    ).order_by(SalesOrder.id.desc()).all()

    result = []
    for o in orders:
        result.append({
            "id": o.id,
            "order_no": o.order_no,
            "customer_name": o.customer.name if o.customer else None,
            "order_date": o.order_date,
            "total_amount": float(o.total_amount or 0),
        })
    return {"data": result, "total": len(result)}
