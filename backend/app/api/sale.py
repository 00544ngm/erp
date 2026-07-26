from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import Optional
from datetime import date, timedelta, datetime
import secrets

from app.database import get_db
from app.auth import get_current_user, require_permission
from app.models import User
from app.models.common import Customer
from app.models.finance import Receivable
from app.models.freight import FreightSettlement
from app.models.inventory import StockEntry, Warehouse
from app.models.sale import SalesOrder, SalesOrderItem
from app.schemas import StatusUpdate, MsgResponse, StatusMsgResponse, PaginatedResponse
from app.schemas.sale import SalesOrderCreate, SalesOrderFullOut, ImportPreviewResponse
from app.services.excel_import import parse_workbook, resolve_item_id, get_or_create_item
from app.api.audit import log_audit

router = APIRouter()


@router.get("/orders", response_model=PaginatedResponse[SalesOrderFullOut])
def list_orders(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(SalesOrder).options(
        joinedload(SalesOrder.items).joinedload(SalesOrderItem.item),
        joinedload(SalesOrder.items).joinedload(SalesOrderItem.warehouse),
        joinedload(SalesOrder.customer),
    )

    if keyword:
        like = f"%{keyword}%"
        query = query.join(SalesOrder.customer, isouter=True).filter(
            SalesOrder.order_no.ilike(like) | Customer.name.ilike(like)
        )
    if status:
        query = query.filter(SalesOrder.status == status)
    else:
        # 默认不显示已取消的订单
        query = query.filter(SalesOrder.status != "cancelled")
    if date_from:
        query = query.filter(SalesOrder.order_date >= date.fromisoformat(date_from))
    if date_to:
        query = query.filter(SalesOrder.order_date <= date.fromisoformat(date_to))

    query = query.order_by(SalesOrder.id.desc())
    total = query.count()
    orders = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"data": [_format_order(o) for o in orders], "total": total}


@router.post("/orders/import-preview", response_model=ImportPreviewResponse)
def import_preview(file: UploadFile = File(...), db: Session = Depends(get_db),
    user: User = Depends(get_current_user)):
    """解析 Excel 或 CSV 文件，返回预览数据"""
    content = file.file.read()
    if not content:
        raise HTTPException(400, "上传文件为空")
    try:
        rows = parse_workbook(content, file.filename or "")
    except Exception as e:
        raise HTTPException(400, f"文件解析失败: {e}")

    if not rows:
        raise HTTPException(400, "文件中没有有效数据")

    # 映射仓库名→ID 和物料名→ID（仓库名去空格）
    warehouses = {w.name.strip(): w.id for w in db.query(Warehouse).all()}
    for row in rows:
        wh_name = row.get("warehouse_name")
        row["warehouse_id"] = warehouses.get(wh_name.strip()) if wh_name else None

        # 物料自动匹配
        row["item_id"] = resolve_item_id(
            db, row.get("item_name"), row.get("item_spec"),
            row.get("item_category"), row.get("item_material"),
        )
        row["item_matched"] = row["item_id"] is not None

    return {"data": rows, "total": len(rows)}


@router.get("/orders/{order_id}", response_model=SalesOrderFullOut)
def get_order(order_id: int, db: Session = Depends(get_db),
    user: User = Depends(get_current_user)):
    order = db.query(SalesOrder).options(
        joinedload(SalesOrder.items).joinedload(SalesOrderItem.item),
        joinedload(SalesOrder.items).joinedload(SalesOrderItem.warehouse),
        joinedload(SalesOrder.customer)
    ).filter(SalesOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    return _format_order(order)


@router.post("/orders", response_model=SalesOrderFullOut)
def create_order(order: SalesOrderCreate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("sale.create"))):
    order_no = f"SO{datetime.now().strftime('%Y%m%d%H%M%S%f')}{secrets.token_hex(2)}"

    db_order = SalesOrder(
        order_no=order_no,
        customer_id=order.customer_id,
        order_date=order.order_date,
        delivery_date=order.delivery_date,
        purchase_order_id=order.purchase_order_id,
        remark=order.remark,
        status="draft",
    )
    db.add(db_order)
    db.flush()

    total = 0
    for item in order.items:
        resolved_item_id = item.item_id
        if resolved_item_id is None:
            resolved_item_id = get_or_create_item(
                db, name=item.item_name or "", spec=item.item_spec,
                category=item.item_category, material=item.item_material,
                origin=item.item_origin, standard=item.item_standard,
                theoretical_weight=item.item_theoretical_weight, unit=item.unit or "件",
            )
        # 自动补算含税金额
        if item.taxed_amount is None and item.taxed_unit_price is not None and item.total_weight is not None:
            item.taxed_amount = round(item.taxed_unit_price * item.total_weight, 2)
        if item.untaxed_amount is None and item.taxed_amount is not None:
            item.untaxed_amount = round(item.taxed_amount / 1.13, 2)
        if item.tax_amount is None and item.taxed_amount is not None and item.untaxed_amount is not None:
            item.tax_amount = round(item.taxed_amount - item.untaxed_amount, 2)
        taxed = item.taxed_amount or 0
        total += taxed
        db_item = SalesOrderItem(
            order_id=db_order.id,
            item_id=resolved_item_id,
            warehouse_id=item.warehouse_id,
            package_no=item.package_no,
            actual_weight=item.actual_weight,
            quantity=item.quantity,
            unit=item.unit,
            pricing_standard=item.pricing_standard,
            total_weight=item.total_weight,
            taxed_unit_price=item.taxed_unit_price,
            taxed_amount=item.taxed_amount,
            untaxed_unit_price=item.untaxed_unit_price,
            untaxed_amount=item.untaxed_amount,
            tax_amount=item.tax_amount,
            contract_no=item.contract_no,
            remark=item.remark,
            item_name=item.item_name,
            item_spec=item.item_spec,
            item_category=item.item_category,
            item_material=item.item_material,
            item_origin=item.item_origin,
            item_standard=item.item_standard,
            item_theoretical_weight=item.item_theoretical_weight,
        )
        db.add(db_item)

    db_order.total_amount = total
    db.flush()
    log_audit(db, user, "create", "sales_order", db_order.id, f"创建销售单 {db_order.order_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    db.refresh(db_order)
    return _format_order(db_order)


@router.put("/orders/{order_id}", response_model=SalesOrderFullOut)
def update_order(order_id: int, order: SalesOrderCreate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("sale.edit"))):
    db_order = db.query(SalesOrder).filter(SalesOrder.id == order_id).first()
    if not db_order:
        raise HTTPException(404, "订单不存在")
    if db_order.status != "draft":
        raise HTTPException(400, "只能编辑草稿状态的订单")

    db_order.customer_id = order.customer_id
    db_order.order_date = order.order_date
    db_order.delivery_date = order.delivery_date
    db_order.purchase_order_id = order.purchase_order_id
    db_order.remark = order.remark

    # 删除旧明细
    db.query(SalesOrderItem).filter(SalesOrderItem.order_id == order_id).delete()

    total = 0
    for item in order.items:
        resolved_item_id = item.item_id
        if resolved_item_id is None:
            resolved_item_id = get_or_create_item(
                db, name=item.item_name or "", spec=item.item_spec,
                category=item.item_category, material=item.item_material,
                origin=item.item_origin, standard=item.item_standard,
                theoretical_weight=item.item_theoretical_weight, unit=item.unit or "件",
            )
        # 自动补算含税金额
        if item.taxed_amount is None and item.taxed_unit_price is not None and item.total_weight is not None:
            item.taxed_amount = round(item.taxed_unit_price * item.total_weight, 2)
        if item.untaxed_amount is None and item.taxed_amount is not None:
            item.untaxed_amount = round(item.taxed_amount / 1.13, 2)
        if item.tax_amount is None and item.taxed_amount is not None and item.untaxed_amount is not None:
            item.tax_amount = round(item.taxed_amount - item.untaxed_amount, 2)
        taxed = item.taxed_amount or 0
        total += taxed
        db_item = SalesOrderItem(
            order_id=db_order.id,
            item_id=resolved_item_id,
            warehouse_id=item.warehouse_id,
            package_no=item.package_no,
            actual_weight=item.actual_weight,
            quantity=item.quantity,
            unit=item.unit,
            pricing_standard=item.pricing_standard,
            total_weight=item.total_weight,
            taxed_unit_price=item.taxed_unit_price,
            taxed_amount=item.taxed_amount,
            untaxed_unit_price=item.untaxed_unit_price,
            untaxed_amount=item.untaxed_amount,
            tax_amount=item.tax_amount,
            contract_no=item.contract_no,
            remark=item.remark,
            item_name=item.item_name,
            item_spec=item.item_spec,
            item_category=item.item_category,
            item_material=item.item_material,
            item_origin=item.item_origin,
            item_standard=item.item_standard,
            item_theoretical_weight=item.item_theoretical_weight,
        )
        db.add(db_item)

    db_order.total_amount = total
    log_audit(db, user, "update", "sales_order", order_id, f"编辑销售单 {db_order.order_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    return _format_order(db_order)


@router.delete("/orders/{order_id}", response_model=MsgResponse)
def delete_order(order_id: int, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("sale.delete"))):
    order = db.query(SalesOrder).filter(SalesOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    if order.status not in ("draft", "cancelled"):
        raise HTTPException(400, "只能删除草稿或已取消的订单")
    db.delete(order)
    log_audit(db, user, "delete", "sales_order", order_id, f"删除销售单 {order.order_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    return {"msg": "ok"}


@router.put("/orders/{order_id}/status", response_model=StatusMsgResponse)
def update_order_status(order_id: int, data: StatusUpdate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("sale.confirm"))):
    order = db.query(SalesOrder).filter(SalesOrder.id == order_id).first()
    if not order:
        raise HTTPException(404, "订单不存在")

    new_status = data.status
    if new_status not in ("draft", "confirmed", "delivered", "cancelled"):
        raise HTTPException(400, f"无效状态: {new_status}")

    old_status = order.status

    # 已发货 → 已取消：级联撤销
    if old_status == "delivered" and new_status == "cancelled":
        # 1. 删除关联的费用结算
        db.query(FreightSettlement).filter(FreightSettlement.sales_order_id == order.id).delete()
        # 2. 创建反向入库冲销出库记录
        for item in order.items:
            if item.warehouse_id:
                entry_no = f"REV{order.order_no}-{item.id}"
                exists_entry = db.query(StockEntry).filter(StockEntry.entry_no == entry_no).first()
                if exists_entry:
                    continue
                entry = StockEntry(
                    entry_no=entry_no,
                    entry_type="inbound",
                    warehouse_id=item.warehouse_id,
                    item_id=item.item_id,
                    quantity=abs(item.actual_weight or 0),
                    unit="kg",
                    ref_order_type="sale_reverse",
                    ref_order_id=order.id,
                )
                db.add(entry)
        # 3. 删除关联的应收款
        db.query(Receivable).filter(Receivable.order_id == order.id).delete()
        order.status = new_status
        db.commit()
        log_audit(db, user, "cancelled", "sales_order", order_id, f"撤销销售单 {order.order_no}（级联：已冲销库存/费用结算/应收款）", ip_address=request.client.host if request.client else None)
        db.commit()
        return {"msg": "ok", "status": new_status}

    # 禁止从终端状态回流
    if old_status in ("cancelled", "delivered"):
        raise HTTPException(400, f"已{'取消' if old_status == 'cancelled' else '发货'}的订单只能撤销，无法变更到其他状态")
    # 禁止从已确认回退到草稿
    if old_status == "confirmed" and new_status == "draft":
        raise HTTPException(400, "已确认的订单无法回退到草稿状态")

    order.status = new_status

    # 发货时自动生成应收款
    if new_status == "delivered" and old_status != "delivered":
        exists = db.query(Receivable).filter(Receivable.order_id == order.id).first()
        if not exists:
            amount = float(order.total_amount or 0)
            receivable = Receivable(
                voucher_no=f"RC{order.order_no}",
                customer_id=order.customer_id,
                order_id=order.id,
                total_amount=amount,
                paid_amount=0,
                balance=amount,
                due_date=date.today() + timedelta(days=30),
                status="unpaid",
            )
            db.add(receivable)

        # 发货前校验库存是否足够（使用行级锁防止并发超卖）
        for item in order.items:
            if item.warehouse_id:
                db.query(StockEntry).filter(
                    StockEntry.item_id == item.item_id,
                    StockEntry.warehouse_id == item.warehouse_id,
                ).with_for_update().all()
                stock_qty = db.query(func.coalesce(func.sum(StockEntry.quantity), 0)).filter(
                    StockEntry.item_id == item.item_id,
                    StockEntry.warehouse_id == item.warehouse_id,
                ).scalar()
                stock_qty = float(stock_qty)
                needed = item.actual_weight or 0
                if stock_qty < needed:
                    item_name = item.item_name or (item.item.name if item.item else "未知物料")
                    raise HTTPException(400, f"库存不足: {item_name}（规格: {item.item_spec or '-'}）当前库存 {stock_qty}kg，需要 {needed}kg")

        # 发货时创建出库库存记录（防重复）
        for item in order.items:
            if item.warehouse_id:
                entry_no = f"OUT{order.order_no}-{item.id}"
                exists_entry = db.query(StockEntry).filter(StockEntry.entry_no == entry_no).first()
                if exists_entry:
                    continue
                entry = StockEntry(
                    entry_no=entry_no,
                    entry_type="outbound",
                    warehouse_id=item.warehouse_id,
                    item_id=item.item_id,
                    quantity=-(item.actual_weight or 0),
                    unit="kg",
                    ref_order_type="sale",
                    ref_order_id=order.id,
                )
                db.add(entry)

    db.commit()
    action_labels = {"confirmed": "确认", "delivered": "发货", "cancelled": "取消"}
    label = action_labels.get(new_status, new_status)
    log_audit(db, user, new_status, "sales_order", order_id, f"{label}销售单 {order.order_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    return {"msg": "ok", "status": new_status}


def _format_order(order: SalesOrder) -> dict:
    items = []
    for oi in order.items:
        item = oi.item
        wh = oi.warehouse
        items.append({
            "id": oi.id,
            "warehouse_name": wh.name if wh else None,
            "order_id": oi.order_id,
            "item_id": oi.item_id,
            "warehouse_id": oi.warehouse_id,
            "package_no": oi.package_no,
            "actual_weight": oi.actual_weight,
            "quantity": oi.quantity,
            "unit": oi.unit,
            "pricing_standard": oi.pricing_standard,
            "total_weight": oi.total_weight,
            "taxed_unit_price": oi.taxed_unit_price,
            "taxed_amount": oi.taxed_amount,
            "untaxed_unit_price": oi.untaxed_unit_price,
            "untaxed_amount": oi.untaxed_amount,
            "tax_amount": oi.tax_amount,
            "contract_no": oi.contract_no,
            "remark": oi.remark,
            "item_name": oi.item_name or (item.name if item else None),
            "item_spec": oi.item_spec or (item.spec if item else None),
            "item_category": oi.item_category or (item.category if item else None),
            "item_material": oi.item_material or (item.material if item else None),
            "item_origin": oi.item_origin or (item.origin if item else None),
            "item_standard": oi.item_standard or (item.standard if item else None),
            "item_theoretical_weight": oi.item_theoretical_weight,
        })
    customer_name = order.customer.name if order.customer else None
    return {
        "id": order.id,
        "order_no": order.order_no,
        "customer_id": order.customer_id,
        "customer_name": customer_name,
        "order_date": order.order_date,
        "delivery_date": order.delivery_date,
        "purchase_order_id": order.purchase_order_id,
        "status": order.status,
        "total_amount": order.total_amount,
        "remark": order.remark,
        "items": items,
    }
