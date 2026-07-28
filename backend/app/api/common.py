import io
import time
from collections import defaultdict
from typing import Optional

from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.auth import hash_password, verify_password, create_access_token, get_current_user, require_permission, get_user_permissions
from app.models import User
from app.models.common import Customer, Supplier, DictEntry
from app.models.inventory import StockEntry
from app.models.finance import Payable, Receivable
from app.models.freight import FreightSettlement
from app.models.purchase import PurchaseOrder, PurchaseOrderItem
from app.models.sale import SalesOrder, SalesOrderItem
from app.schemas import LoginRequest, Token, MsgResponse, MsgIdResponse, PaginatedResponse, DataResponse
from app.schemas.common import CustomerCreate, CustomerUpdate, CustomerOut, SupplierCreate, SupplierUpdate, SupplierOut, DictEntryCreate, DictEntryUpdate, DictEntryOut, DictSeedResponse, UserProfile

router = APIRouter()

# ─── 登录防暴力破解 ──────────────────────────────────────────
_LOGIN_ATTEMPTS: dict[str, list[float]] = defaultdict(list)
_LOGIN_WINDOW = 900  # 15 分钟
_LOGIN_MAX_ATTEMPTS = 5


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_login_rate_limit(ip: str) -> None:
    now = time.time()
    attempts = _LOGIN_ATTEMPTS[ip]
    # 清理超时记录
    _LOGIN_ATTEMPTS[ip] = [t for t in attempts if now - t < _LOGIN_WINDOW]
    if len(_LOGIN_ATTEMPTS[ip]) >= _LOGIN_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"登录失败次数过多，请 {_LOGIN_WINDOW // 60} 分钟后再试",
        )


@router.post("/login", response_model=Token)
def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = _get_client_ip(request)
    _check_login_rate_limit(ip)

    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        _LOGIN_ATTEMPTS[ip].append(time.time())
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账户已停用")

    # 登录成功，清除该 IP 的失败记录
    _LOGIN_ATTEMPTS.pop(ip, None)
    access_token = create_access_token(data={"sub": user.id})
    return Token(access_token=access_token)


@router.get("/me", response_model=UserProfile)
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    roles = [{"id": ur.role.id, "name": ur.role.name, "code": ur.role.code} for ur in user.roles]
    permissions = sorted(get_user_permissions(user, db))
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "roles": roles,
        "permissions": permissions,
    }


@router.get("/suppliers", response_model=PaginatedResponse[SupplierOut])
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


@router.post("/suppliers", status_code=201, response_model=MsgIdResponse)
def create_supplier(data: SupplierCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    db_obj = Supplier(**data.model_dump())
    db.add(db_obj)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "供应商编码已存在")
    db.refresh(db_obj)
    return {"msg": "ok", "id": db_obj.id}


@router.put("/suppliers/{supplier_id}", response_model=MsgResponse)
def update_supplier(supplier_id: int, data: SupplierUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    obj = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not obj:
        raise HTTPException(404, "供应商不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "供应商编码已存在")
    return {"msg": "ok"}


@router.get("/customers", response_model=PaginatedResponse[CustomerOut])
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


@router.post("/customers", status_code=201, response_model=MsgIdResponse)
def create_customer(data: CustomerCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    db_obj = Customer(**data.model_dump())
    db.add(db_obj)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "客户编码已存在")
    db.refresh(db_obj)
    return {"msg": "ok", "id": db_obj.id}


@router.put("/customers/{customer_id}", response_model=MsgResponse)
def update_customer(customer_id: int, data: CustomerUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("inventory.manage"))):
    obj = db.query(Customer).filter(Customer.id == customer_id).first()
    if not obj:
        raise HTTPException(404, "客户不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "客户编码已存在")
    return {"msg": "ok"}


# 预置数据字典初始数据（必须在参数化路由之前定义）
_SEEDS = {
    "category": ["板材", "型材", "管材", "建材"],
    "material": ["Q235B", "Q355B", "Q345B", "20#", "45#", "40Cr", "304不锈钢", "316L不锈钢"],
    "origin": ["唐山", "鞍山", "天津", "上海", "宝钢", "武钢", "马钢", "日照", "莱钢", "首钢"],
    "standard": ["国标", "美标", "日标", "欧标"],
    "unit": ["件", "根", "支", "张", "吨"],
    "spec": ["5.75*1500*C", "5.75*1250*C", "20#A*9m", "20#B*9m", "89*4.5*6m", "159*6*6m", "HRB400E 25*9m", "HRB400E 22*9m", "30*2200*L", "40*2200*L"],
    "item_name": ["螺纹钢", "线材", "盘螺", "圆钢", "角钢", "槽钢", "工字钢", "H型钢", "中厚板", "热卷", "冷卷", "镀锌卷", "不锈钢板", "无缝管", "焊管", "镀锌管", "方管", "矩形管", "扁钢", "方钢"],
}


@router.post("/reset", response_model=MsgResponse)
def reset_system(db: Session = Depends(get_db), user: User = Depends(require_permission("system.reset"))):
    """清空所有业务数据，保留基础档案和系统设置"""
    db.query(StockEntry).delete()
    db.query(Payable).delete()
    db.query(Receivable).delete()
    db.query(FreightSettlement).delete()
    db.query(SalesOrderItem).delete()
    db.query(SalesOrder).delete()
    db.query(PurchaseOrderItem).delete()
    db.query(PurchaseOrder).delete()
    db.commit()
    return {"msg": "ok"}


@router.get("/import-template")
def download_import_template():
    """下载导入模板 Excel 文件"""
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "导入模板"

    headers = [
        ("品名", "物料名称，如 螺纹钢、热卷"),
        ("规格", "如 HRB400E 25*9m、5.75*1500*C"),
        ("材质", "如 Q235B、Q355B、304不锈钢"),
        ("产地", "如 唐山、鞍山、天津"),
        ("类别", "如 板材、型材、管材、建材"),
        ("标准", "如 国标、美标"),
        ("仓库", "仓库名称（系统中已存在的）"),
        ("包号", "包号/捆号，可选"),
        ("理计单重", "理论单重，数字"),
        ("数量", "数量，数字"),
        ("单位", "如 吨、件、根、张"),
        ("总重量", "总重量，数字，可选"),
        ("含税单价", "含税单价，数字"),
        ("不含税单价", "不含税单价，数字，可选"),
        ("含税金额", "含税金额，数字，可选"),
        ("不含税金额", "不含税金额，数字，可选"),
        ("税额", "税额，数字，可选"),
        ("合同号", "合同号，可选"),
        ("备注", "备注，可选"),
    ]

    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for col_idx, (label, _) in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=label)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align

    # 示例数据行
    sample = ["螺纹钢", "HRB400E 25*9m", "Q235B", "唐山", "建材", "国标",
              "主仓库", "A001", 3.85, 10, "吨", 38.5, 3850, None, None, None, None, "HT2024001", "示例数据"]

    for col_idx, val in enumerate(sample, 1):
        cell = ws.cell(row=2, column=col_idx, value=val)
        cell.alignment = Alignment(horizontal="center")

    # 冻结首行
    ws.freeze_panes = "A2"
    # 设置列宽
    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 16

    # 隐藏的帮助 sheet
    ws2 = wb.create_sheet(title="填写说明")
    ws2.cell(row=1, column=1, value="字段").font = Font(bold=True)
    ws2.cell(row=1, column=2, value="说明").font = Font(bold=True)
    ws2.cell(row=1, column=3, value="是否必填").font = Font(bold=True)
    for i, (label, tip) in enumerate(headers, 2):
        ws2.cell(row=i, column=1, value=label)
        ws2.cell(row=i, column=2, value=tip)
    ws2.column_dimensions["A"].width = 14
    ws2.column_dimensions["B"].width = 40
    ws2.column_dimensions["C"].width = 14

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote('导入模板.xlsx')}"},
    )


@router.post("/dict/seed", response_model=DictSeedResponse)
def seed_dict(db: Session = Depends(get_db), user: User = Depends(require_permission("system.dict")),
              reset: bool = False):
    """预置数据字典。reset=true 时先清空所有字典数据再重新插入。"""
    if reset:
        db.query(DictEntry).delete()
    count = 0
    for dtype, labels in _SEEDS.items():
        existing = db.query(DictEntry).filter(DictEntry.dict_type == dtype).count()
        if existing > 0:
            continue
        for i, label in enumerate(labels):
            db.add(DictEntry(dict_type=dtype, label=label, sort_order=i))
            count += 1
    db.commit()
    return {"msg": "ok", "inserted": count, "reset": reset if reset else None}


@router.get("/dict/{dict_type}", response_model=DataResponse[DictEntryOut])
def list_dict(dict_type: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(DictEntry).filter(
        DictEntry.dict_type == dict_type,
        DictEntry.is_active == True,
    ).order_by(DictEntry.sort_order).all()
    return {"data": items}


@router.post("/dict/{dict_type}", status_code=201, response_model=MsgIdResponse)
def create_dict(dict_type: str, data: DictEntryCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.dict"))):
    db_obj = DictEntry(dict_type=dict_type, label=data.label, sort_order=data.sort_order)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return {"msg": "ok", "id": db_obj.id}


@router.put("/dict/{dict_type}/{entry_id}", response_model=MsgResponse)
def update_dict(dict_type: str, entry_id: int, data: DictEntryUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.dict"))):
    entry = db.query(DictEntry).filter(DictEntry.id == entry_id, DictEntry.dict_type == dict_type).first()
    if not entry:
        raise HTTPException(404, "字典项不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(entry, k, v)
    db.commit()
    return {"msg": "ok"}


@router.delete("/dict/{dict_type}/{entry_id}", response_model=MsgResponse)
def delete_dict(dict_type: str, entry_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("system.dict"))):
    entry = db.query(DictEntry).filter(DictEntry.id == entry_id, DictEntry.dict_type == dict_type).first()
    if not entry:
        raise HTTPException(404, "字典项不存在")
    db.delete(entry)
    db.commit()
    return {"msg": "ok"}
