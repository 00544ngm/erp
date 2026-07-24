from io import BytesIO
from typing import Any, Optional

import openpyxl
from sqlalchemy.orm import Session

from app.models.inventory import Item


# Excel 23 列与模型字段映射（按列顺序）
COLUMN_MAP = [
    (1, "seq", None),                        # 序号 — 跳过
    (2, "item_category", str),
    (3, "item_name", str),
    (4, "item_spec", str),
    (5, "item_material", str),
    (6, "item_origin", str),
    (7, "warehouse_name", str),
    (8, "package_no", str),
    (9, "item_theoretical_weight", float),
    (10, "actual_weight", float),
    (11, "quantity", float),
    (12, "unit", str),
    (13, "pricing_standard", str),
    (14, "total_weight", float),
    (15, "taxed_unit_price", float),
    (16, "taxed_amount", float),
    (17, "untaxed_unit_price", float),
    (18, "untaxed_amount", float),
    (19, "tax_amount", float),
    (20, "non_tax_amount", float),
    (21, "item_standard", str),
    (22, "contract_no", str),
    (23, "remark", str),
]


def parse_workbook(file_content: bytes) -> list[dict[str, Any]]:
    """解析 Excel 工作簿，返回行数据列表。第一行为表头，从第二行开始解析数据。"""
    wb = openpyxl.load_workbook(BytesIO(file_content), data_only=True)
    ws = wb.active
    if ws is None:
        raise ValueError("工作簿中没有工作表")

    rows = []
    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if row_idx == 1:
            continue  # 跳过表头
        if all(cell is None or (isinstance(cell, str) and cell.strip() == "") for cell in row):
            continue  # 跳过空行

        item = {}
        for col_idx, field_name, cast_type in COLUMN_MAP:
            if field_name is None:
                continue  # 跳过序号
            cell_value = row[col_idx - 1] if col_idx - 1 < len(row) else None
            if cell_value is not None:
                try:
                    if cast_type is float:
                        cell_value = float(cell_value)
                    elif cast_type is str:
                        cell_value = str(cell_value).strip()
                except (ValueError, TypeError):
                    cell_value = None
            item[field_name] = cell_value
        rows.append(item)

    return rows


def resolve_item_id(
    db: Session,
    name: Optional[str],
    spec: Optional[str],
    category: Optional[str],
    material: Optional[str],
) -> Optional[int]:
    """按品名+规格+类别+材质查找已有物料，匹配返回 id，否则返回 None。"""
    if not name:
        return None
    q = db.query(Item).filter(Item.name == name, Item.is_active == True)
    if spec:
        q = q.filter(Item.spec == spec)
    if category:
        q = q.filter(Item.category == category)
    if material:
        q = q.filter(Item.material == material)
    item = q.first()
    return item.id if item else None


def get_or_create_item(
    db: Session,
    name: str,
    spec: Optional[str] = None,
    category: Optional[str] = None,
    material: Optional[str] = None,
    origin: Optional[str] = None,
    standard: Optional[str] = None,
    theoretical_weight: Optional[float] = None,
    unit: str = "件",
) -> int:
    """查找或创建物料，返回 item_id。"""
    item_id = resolve_item_id(db, name, spec, category, material)
    if item_id is not None:
        return item_id

    count = db.query(Item).count()
    code = f"IMP{count + 1:04d}"
    new_item = Item(
        code=code,
        name=name,
        spec=spec,
        category=category,
        material=material,
        origin=origin,
        standard=standard,
        theoretical_weight=theoretical_weight,
        unit=unit,
    )
    db.add(new_item)
    db.flush()
    return new_item.id
