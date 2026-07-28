from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import Optional

from app.database import get_db
from app.auth import get_current_user, require_permission
from app.models import User
from app.models.inventory import Item, Warehouse, StockEntry
from app.models.purchase import PurchaseOrderItem
from app.models.sale import SalesOrderItem
from app.schemas import MsgResponse, MsgIdResponse, PaginatedResponse, DataResponse
from app.schemas.inventory import (
    ItemCreate, ItemUpdate, ItemOut,
    WarehouseCreate, WarehouseUpdate, WarehouseOut,
    StockItemOut, StockTransactionOut,
)

router = APIRouter()


@router.get("/items", response_model=PaginatedResponse[ItemOut])
def list_items(
    keyword: Optional[str] = None,
    category: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(Item).filter(Item.is_active == True)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(
            Item.name.ilike(like) | Item.spec.ilike(like) | Item.code.ilike(like)
        )
    if category:
        q = q.filter(Item.category == category)
    q = q.order_by(Item.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return {"data": items, "total": total}


@router.post("/items", status_code=201, response_model=MsgIdResponse)
def create_item(item: ItemCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    exists = db.query(Item).filter(Item.code == item.code).first()
    if exists:
        raise HTTPException(400, "物料编码已存在")
    db_item = Item(**item.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return {"msg": "ok", "id": db_item.id}


@router.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(Item).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(404, "物料不存在")
    return item


@router.put("/items/{item_id}", response_model=MsgResponse)
def update_item(item_id: int, data: ItemUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    item = db.query(Item).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(404, "物料不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    return {"msg": "ok"}


@router.delete("/items/{item_id}", response_model=MsgResponse)
def delete_item(item_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    item = db.query(Item).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(404, "物料不存在")

    # 检查引用约束
    stock_cnt = db.query(StockEntry).filter(StockEntry.item_id == item_id).count()
    po_cnt = db.query(PurchaseOrderItem).filter(PurchaseOrderItem.item_id == item_id).count()
    so_cnt = db.query(SalesOrderItem).filter(SalesOrderItem.item_id == item_id).count()
    if stock_cnt or po_cnt or so_cnt:
        parts = []
        if stock_cnt: parts.append(f"库存记录 {stock_cnt} 条")
        if po_cnt: parts.append(f"采购单明细 {po_cnt} 条")
        if so_cnt: parts.append(f"销售单明细 {so_cnt} 条")
        raise HTTPException(400, f"该物料已被引用，无法删除（{'，'.join(parts)}）")

    db.delete(item)
    db.commit()
    return {"msg": "ok"}


@router.get("/warehouses", response_model=DataResponse[WarehouseOut])
def list_warehouses(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    whs = db.query(Warehouse).filter(Warehouse.is_active == True).order_by(Warehouse.code).all()
    return {"data": whs}


@router.post("/warehouses", status_code=201, response_model=MsgIdResponse)
def create_warehouse(data: WarehouseCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    db_obj = Warehouse(**data.model_dump())
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return {"msg": "ok", "id": db_obj.id}


@router.put("/warehouses/{warehouse_id}", response_model=MsgResponse)
def update_warehouse(warehouse_id: int, data: WarehouseUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    obj = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not obj:
        raise HTTPException(404, "仓库不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    return {"msg": "ok"}


@router.delete("/warehouses/{warehouse_id}", response_model=MsgResponse)
def delete_warehouse(warehouse_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    obj = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not obj:
        raise HTTPException(404, "仓库不存在")
    stock_count = db.query(StockEntry).filter(StockEntry.warehouse_id == warehouse_id).count()
    if stock_count > 0:
        raise HTTPException(400, f"该仓库下存在 {stock_count} 条库存记录，无法删除")
    db.delete(obj)
    db.commit()
    return {"msg": "ok"}


@router.get("/stock", response_model=PaginatedResponse[StockItemOut])
def list_stock(
    keyword: Optional[str] = None,
    warehouse_id: Optional[int] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(
        StockEntry.item_id,
        Item.code.label("item_code"),
        Item.name.label("item_name"),
        Item.spec.label("item_spec"),
        Item.category.label("item_category"),
        Item.material.label("item_material"),
        Item.min_stock,
        StockEntry.warehouse_id,
        Warehouse.name.label("warehouse_name"),
        func.sum(StockEntry.quantity).label("quantity"),
        StockEntry.unit,
    ).join(Item, StockEntry.item_id == Item.id
    ).join(Warehouse, StockEntry.warehouse_id == Warehouse.id
    )

    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            Item.code.ilike(like) | Item.name.ilike(like) | Item.spec.ilike(like)
        )
    if warehouse_id:
        query = query.filter(StockEntry.warehouse_id == warehouse_id)

    rows = query.group_by(
        StockEntry.item_id, Item.code, Item.name, Item.spec, Item.category, Item.material,
        Item.min_stock, StockEntry.warehouse_id, Warehouse.name, StockEntry.unit,
    ).all()
    result = []
    for r in rows:
        qty = float(r.quantity)
        min_stock = float(r.min_stock) if r.min_stock else 0
        result.append({
            "item_id": r.item_id,
            "item_code": r.item_code,
            "item_name": r.item_name,
            "item_spec": r.item_spec,
            "item_category": r.item_category,
            "item_material": r.item_material,
            "warehouse_id": r.warehouse_id,
            "warehouse_name": r.warehouse_name,
            "quantity": qty,
            "unit": r.unit,
            "min_stock": min_stock if min_stock > 0 else None,
            "stock_warning": min_stock > 0 and qty < min_stock,
        })
    return {"data": result, "total": len(result)}


@router.get("/stock/transactions", response_model=PaginatedResponse[StockTransactionOut])
def list_stock_transactions(
    item_id: Optional[int] = None,
    warehouse_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(StockEntry).options(
        joinedload(StockEntry.item),
        joinedload(StockEntry.warehouse),
    ).order_by(StockEntry.created_at.desc())

    if item_id:
        q = q.filter(StockEntry.item_id == item_id)
    if warehouse_id:
        q = q.filter(StockEntry.warehouse_id == warehouse_id)

    total = q.count()
    entries = q.offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for e in entries:
        result.append({
            "id": e.id,
            "entry_no": e.entry_no,
            "entry_type": e.entry_type,
            "warehouse_id": e.warehouse_id,
            "warehouse_name": e.warehouse.name if e.warehouse else None,
            "item_id": e.item_id,
            "item_name": e.item.name if e.item else None,
            "item_code": e.item.code if e.item else None,
            "quantity": e.quantity,
            "unit": e.unit,
            "ref_order_type": e.ref_order_type,
            "ref_order_id": e.ref_order_id,
            "remark": e.remark,
            "created_at": e.created_at,
        })
    return {"data": result, "total": total}
