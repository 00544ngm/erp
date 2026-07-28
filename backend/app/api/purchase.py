from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from sqlalchemy import func, and_
from sqlalchemy.orm import Session, joinedload
from typing import Optional
from datetime import date, timedelta, datetime
import secrets

from app.database import get_db
from app.auth import get_current_user, require_permission
from app.models import User
from app.models.common import Supplier
from app.models.finance import Payable
from app.models.inventory import StockEntry, Warehouse
from app.models.purchase import PurchaseOrder, PurchaseOrderItem
from app.models.sale import SalesOrder, SalesOrderItem
from app.schemas import StatusUpdate, MsgResponse, StatusMsgResponse, PaginatedResponse
from app.schemas.purchase import PurchaseOrderCreate, PurchaseOrderFullOut, ImportPreviewResponse
from app.services.excel_import import parse_workbook, resolve_item_id, get_or_create_item
from app.api.audit import log_audit
from app.services.tax import calc_item_tax

router = APIRouter()


@router.get("/orders", response_model=PaginatedResponse[PurchaseOrderFullOut])
def list_orders(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    exclude_fully_used: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    query = db.query(PurchaseOrder).options(
        joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.item),
        joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.warehouse),
        joinedload(PurchaseOrder.supplier),
    )

    if keyword:
        like = f"%{keyword}%"
        query = query.join(PurchaseOrder.supplier, isouter=True).filter(
            PurchaseOrder.order_no.ilike(like) | Supplier.name.ilike(like)
        )
    if status:
        query = query.filter(PurchaseOrder.status == status)
    else:
        # 默认不显示已取消的订单
        query = query.filter(PurchaseOrder.status != "cancelled")
    if date_from:
        query = query.filter(PurchaseOrder.order_date >= date.fromisoformat(date_from))
    if date_to:
        query = query.filter(PurchaseOrder.order_date <= date.fromisoformat(date_to))

    if exclude_fully_used:
        # 排除所有明细已被销售单引用完毕的采购单
        # 计算每个采购单物料已被关联销售单（未取消）引用的数量
        used = (
            db.query(
                SalesOrderItem.item_id,
                SalesOrder.purchase_order_id,
                func.sum(SalesOrderItem.quantity).label('used_qty')
            )
            .join(SalesOrder)
            .filter(SalesOrder.status != 'cancelled', SalesOrder.purchase_order_id.isnot(None))
            .group_by(SalesOrderItem.item_id, SalesOrder.purchase_order_id)
            .subquery()
        )
        # 只要有任意一个物料剩余数量 >0，该采购单就应显示
        po_with_remaining = (
            db.query(PurchaseOrderItem.order_id)
            .outerjoin(
                used,
                and_(
                    used.c.purchase_order_id == PurchaseOrderItem.order_id,
                    used.c.item_id == PurchaseOrderItem.item_id
                )
            )
            .group_by(PurchaseOrderItem.order_id)
            .having(
                func.max(
                    PurchaseOrderItem.quantity - func.coalesce(used.c.used_qty, 0)
                ) > 0
            )
            .subquery()
        )
        query = query.filter(PurchaseOrder.id.in_(po_with_remaining))

    query = query.order_by(PurchaseOrder.id.desc())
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


@router.get("/orders/{order_id}", response_model=PurchaseOrderFullOut)
def get_order(order_id: int, db: Session = Depends(get_db),
    user: User = Depends(get_current_user)):
    order = db.query(PurchaseOrder).options(
        joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.item),
        joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.warehouse),
        joinedload(PurchaseOrder.supplier),
    ).filter(PurchaseOrder.id == order_id).first()
    if not order:
        raise HTTPException(404, "订单不存在")
    return _format_order(order)


@router.post("/orders", response_model=PurchaseOrderFullOut)
def create_order(order: PurchaseOrderCreate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("purchase.create"))):
    order_no = f"PO{datetime.now().strftime('%Y%m%d%H%M%S%f')}{secrets.token_hex(2)}"

    db_order = PurchaseOrder(
        order_no=order_no,
        supplier_id=order.supplier_id,
        order_date=order.order_date,
        expected_date=order.expected_date,
        remark=order.remark,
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
        calc_item_tax(item)
        db_item = PurchaseOrderItem(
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
            processing_fee=item.processing_fee,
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
        db_order.items.append(db_item)
        total += (item.taxed_amount or 0) + (item.processing_fee or 0)

    db_order.total_amount = total
    db.add(db_order)
    db.flush()
    log_audit(db, user, "create", "purchase_order", db_order.id, f"创建采购单 {db_order.order_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    db.refresh(db_order)
    return _format_order(db_order)


@router.put("/orders/{order_id}", response_model=PurchaseOrderFullOut)
def update_order(order_id: int, order: PurchaseOrderCreate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("purchase.edit"))):
    db_order = db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).first()
    if not db_order:
        raise HTTPException(404, "订单不存在")
    if db_order.status != "draft":
        raise HTTPException(400, "只能编辑草稿状态的订单")

    db_order.supplier_id = order.supplier_id
    db_order.order_date = order.order_date
    db_order.expected_date = order.expected_date
    db_order.remark = order.remark

    # 删除旧明细
    db.query(PurchaseOrderItem).filter(PurchaseOrderItem.order_id == order_id).delete()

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
        calc_item_tax(item)
        taxed = item.taxed_amount or 0
        total += taxed + (item.processing_fee or 0)
        db_item = PurchaseOrderItem(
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
            processing_fee=item.processing_fee,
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
    log_audit(db, user, "update", "purchase_order", order_id, f"编辑采购单 {db_order.order_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    return _format_order(db_order)


def _format_order(order: PurchaseOrder) -> dict:
    items = []
    for oi in order.items:
        item = oi.item
        wh = oi.warehouse
        items.append({
            "id": oi.id,
            "order_id": oi.order_id,
            "item_id": oi.item_id,
            "warehouse_id": oi.warehouse_id,
            "warehouse_name": wh.name if wh else None,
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
            "processing_fee": oi.processing_fee,
        })
    supplier_name = order.supplier.name if order.supplier else None
    return {
        "id": order.id,
        "order_no": order.order_no,
        "supplier_id": order.supplier_id,
        "supplier_name": supplier_name,
        "order_date": order.order_date,
        "expected_date": order.expected_date,
        "status": order.status,
        "total_amount": order.total_amount,
        "remark": order.remark,
        "items": items,
    }


@router.delete("/orders/{order_id}", response_model=MsgResponse)
def delete_order(order_id: int, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("purchase.delete"))):
    order = db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).first()
    if not order:
        raise HTTPException(404, "订单不存在")
    if order.status not in ("draft", "cancelled"):
        raise HTTPException(400, "只能删除草稿或已取消的订单")
    db.delete(order)
    log_audit(db, user, "delete", "purchase_order", order_id, f"删除采购单 {order.order_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    return {"msg": "ok"}


@router.put("/orders/{order_id}/status", response_model=StatusMsgResponse)
def update_order_status(order_id: int, data: StatusUpdate, request: Request, db: Session = Depends(get_db),
    user: User = Depends(require_permission("purchase.confirm"))):
    order = db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).first()
    if not order:
        raise HTTPException(404, "订单不存在")

    old_status = order.status
    new_status = data.status
    if new_status not in ("draft", "confirmed", "received", "cancelled"):
        raise HTTPException(400, f"无效状态: {new_status}")

    # 已入库 → 已取消：级联撤销（需先检查关联销售单）
    if old_status == "received" and new_status == "cancelled":
        active_sales = db.query(SalesOrder).filter(
            SalesOrder.purchase_order_id == order.id,
            SalesOrder.status != "cancelled",
        ).count()
        if active_sales > 0:
            raise HTTPException(400, f"该采购单关联的销售单尚未全部撤销（{active_sales} 单未撤销），请先撤销所有关联销售单")

        # 1. 创建反向出库冲销入库记录
        for item in order.items:
            if item.warehouse_id:
                entry_no = f"REV{order.order_no}-{item.id}"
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
                    ref_order_type="purchase_reverse",
                    ref_order_id=order.id,
                )
                db.add(entry)
        # 2. 删除关联的应付款
        db.query(Payable).filter(Payable.order_id == order.id).delete()
        order.status = new_status
        db.commit()
        log_audit(db, user, "cancelled", "purchase_order", order_id, f"撤销采购单 {order.order_no}（级联：已冲销库存/应付款）", ip_address=request.client.host if request.client else None)
        db.commit()
        return {"msg": "ok", "status": new_status}

    # 禁止从终端状态回流
    if old_status in ("cancelled", "received"):
        raise HTTPException(400, f"已{'取消' if old_status == 'cancelled' else '入库'}的订单无法变更状态")
    # 禁止从已确认回退到草稿
    if old_status == "confirmed" and new_status == "draft":
        raise HTTPException(400, "已确认的订单无法回退到草稿状态")

    order.status = new_status

    # 入库时自动生成应付款
    if new_status == "received" and old_status != "received":
        exists = db.query(Payable).filter(Payable.order_id == order.id).first()
        if not exists:
            amount = float(order.total_amount or 0)
            payable = Payable(
                voucher_no=f"PY{order.order_no}",
                supplier_id=order.supplier_id,
                order_id=order.id,
                total_amount=amount,
                paid_amount=0,
                balance=amount,
                due_date=date.today() + timedelta(days=30),
                status="unpaid",
            )
            db.add(payable)

        # 入库时创建库存记录（防重复）
        for item in order.items:
            if item.warehouse_id:
                entry_no = f"IN{order.order_no}-{item.id}"
                exists_entry = db.query(StockEntry).filter(StockEntry.entry_no == entry_no).first()
                if exists_entry:
                    continue
                entry = StockEntry(
                    entry_no=entry_no,
                    entry_type="inbound",
                    warehouse_id=item.warehouse_id,
                    item_id=item.item_id,
                    quantity=item.actual_weight or 0,
                    unit="kg",
                    ref_order_type="purchase",
                    ref_order_id=order.id,
                )
                db.add(entry)

    db.commit()
    action_labels = {"confirmed": "确认", "received": "入库", "cancelled": "取消"}
    label = action_labels.get(new_status, new_status)
    log_audit(db, user, new_status, "purchase_order", order_id, f"{label}采购单 {order.order_no}", ip_address=request.client.host if request.client else None)
    db.commit()
    return {"msg": "ok", "status": new_status}
