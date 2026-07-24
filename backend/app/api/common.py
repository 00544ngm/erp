from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.auth import hash_password, verify_password, create_access_token, get_current_user, require_permission
from app.models import User
from app.models.common import Customer, Supplier, DictEntry
from app.models.purchase import PurchaseOrderItem
from app.models.sale import SalesOrderItem
from app.schemas import LoginRequest, Token
from app.schemas.common import CustomerCreate, CustomerUpdate, SupplierCreate, SupplierUpdate, DictEntryCreate, DictEntryUpdate

router = APIRouter()


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账户已停用")
    access_token = create_access_token(data={"sub": user.id})
    return Token(access_token=access_token)


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    roles = [{"id": ur.role.id, "name": ur.role.name, "code": ur.role.code} for ur in user.roles]
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "roles": roles,
    }


@router.get("/suppliers")
def list_suppliers(
    page: int = 1,
    page_size: int = 50,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(Supplier).filter(Supplier.is_active == True)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(Supplier.name.ilike(like) | Supplier.code.ilike(like))
    total = q.count()
    suppliers = q.order_by(Supplier.code).offset((page - 1) * page_size).limit(page_size).all()
    return {"data": suppliers, "total": total}


@router.post("/suppliers", status_code=201)
def create_supplier(data: SupplierCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    db_obj = Supplier(**data.model_dump())
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return {"msg": "ok", "id": db_obj.id}


@router.put("/suppliers/{supplier_id}")
def update_supplier(supplier_id: int, data: SupplierUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    obj = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not obj:
        raise HTTPException(404, "供应商不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    return {"msg": "ok"}


@router.get("/customers")
def list_customers(
    page: int = 1,
    page_size: int = 50,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(Customer).filter(Customer.is_active == True)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(Customer.name.ilike(like) | Customer.code.ilike(like))
    total = q.count()
    customers = q.order_by(Customer.code).offset((page - 1) * page_size).limit(page_size).all()
    return {"data": customers, "total": total}


@router.post("/customers", status_code=201)
def create_customer(data: CustomerCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    db_obj = Customer(**data.model_dump())
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return {"msg": "ok", "id": db_obj.id}


@router.put("/customers/{customer_id}")
def update_customer(customer_id: int, data: CustomerUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    obj = db.query(Customer).filter(Customer.id == customer_id).first()
    if not obj:
        raise HTTPException(404, "客户不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    return {"msg": "ok"}


@router.get("/package-numbers")
def list_package_numbers(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    po_nos = db.query(PurchaseOrderItem.package_no).distinct().all()
    so_nos = db.query(SalesOrderItem.package_no).distinct().all()
    all_nos = set()
    for (no,) in po_nos:
        if no:
            all_nos.add(no)
    for (no,) in so_nos:
        if no:
            all_nos.add(no)
    return {"data": sorted(all_nos)}


# 预置数据字典初始数据（必须在参数化路由之前定义）
@router.post("/dict/seed")
def seed_dict(db: Session = Depends(get_db), user: User = Depends(require_permission("system.dict"))):
    seeds = {
        "category": ["板材", "型材", "管材", "建材"],
        "material": ["Q235B", "Q355B", "Q345B", "20#", "45#", "40Cr", "304不锈钢", "316L不锈钢"],
        "origin": ["唐山", "鞍山", "天津", "上海", "宝钢", "武钢", "马钢", "日照", "莱钢", "首钢"],
        "standard": ["国标", "美标", "日标", "欧标"],
        "unit": ["件", "根", "支", "张", "吨"],
        "package_no": ["卡号A", "卡号B", "捆包001"],
        "spec": ["5.75*1500*C", "5.75*1250*C", "20#A*9m", "20#B*9m", "89*4.5*6m", "159*6*6m", "HRB400E 25*9m", "HRB400E 22*9m", "30*2200*L", "40*2200*L"],
    }
    count = 0
    for dtype, labels in seeds.items():
        existing = db.query(DictEntry).filter(DictEntry.dict_type == dtype).count()
        if existing > 0:
            continue
        for i, label in enumerate(labels):
            db.add(DictEntry(dict_type=dtype, label=label, sort_order=i))
            count += 1
    db.commit()
    return {"msg": "ok", "inserted": count}


@router.get("/dict/{dict_type}")
def list_dict(dict_type: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(DictEntry).filter(
        DictEntry.dict_type == dict_type,
        DictEntry.is_active == True,
    ).order_by(DictEntry.sort_order).all()
    return {"data": items}


@router.post("/dict/{dict_type}", status_code=201)
def create_dict(dict_type: str, data: DictEntryCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.dict"))):
    db_obj = DictEntry(dict_type=dict_type, label=data.label, sort_order=data.sort_order)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return {"msg": "ok", "id": db_obj.id}


@router.put("/dict/{dict_type}/{entry_id}")
def update_dict(dict_type: str, entry_id: int, data: DictEntryUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.dict"))):
    entry = db.query(DictEntry).filter(DictEntry.id == entry_id, DictEntry.dict_type == dict_type).first()
    if not entry:
        raise HTTPException(404, "字典项不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(entry, k, v)
    db.commit()
    return {"msg": "ok"}


@router.delete("/dict/{dict_type}/{entry_id}")
def delete_dict(dict_type: str, entry_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("system.dict"))):
    entry = db.query(DictEntry).filter(DictEntry.id == entry_id, DictEntry.dict_type == dict_type).first()
    if not entry:
        raise HTTPException(404, "字典项不存在")
    db.delete(entry)
    db.commit()
    return {"msg": "ok"}
