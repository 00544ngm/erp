import csv
import io
from typing import Any, Optional

import openpyxl
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.inventory import Item


# 表头关键词 → 字段名映射（每个表头匹配第一个命中的关键词）
# 重要：更具体的关键词必须在前（如"不含税单价"在"含税单价"之前）
HEADER_KEYWORDS = {
    "品名": "item_name",
    "规格": "item_spec",
    "材质": "item_material",
    "产地": "item_origin",
    "仓库": "warehouse_name",
    "包号": "package_no",
    "捆号": "package_no",
    "理计单重": "item_theoretical_weight",
    "理论单重": "item_theoretical_weight",
    "实际单重": "actual_weight",
    "数量单位": "unit",
    "数量": "quantity",
    "单位": "unit",
    "计费标准": "pricing_standard",
    "计价标准": "pricing_standard",
    "总重量": "total_weight",
    "不含税单价": "untaxed_unit_price",
    "含税单价": "taxed_unit_price",
    "不含税金额": "untaxed_amount",
    "含税金额": "taxed_amount",
    "税额": "tax_amount",
    "标准": "item_standard",
    "合同号": "contract_no",
    "合同": "contract_no",
    "备注": "remark",
    "类别": "item_category",
    "序号": None,
}


# 字段类型映射
FIELD_TYPES: dict[str, type] = {
    "item_theoretical_weight": float,
    "actual_weight": float,
    "quantity": float,
    "total_weight": float,
    "taxed_unit_price": float,
    "taxed_amount": float,
    "untaxed_unit_price": float,
    "untaxed_amount": float,
    "tax_amount": float,
}


def _build_column_map(headers: list[Any]) -> list[tuple[int, str | None, type | None]]:
    """根据表头行动态构建列映射 [(列索引, 字段名, 类型), ...]。"""
    result = []
    for col_idx, header in enumerate(headers):
        if header is None:
            result.append((col_idx, None, None))
            continue
        header_str = str(header).strip()
        field_name = None
        for keyword, fname in HEADER_KEYWORDS.items():
            if keyword in header_str:
                field_name = fname
                break
        if field_name is None:
            result.append((col_idx, None, None))
        else:
            result.append((col_idx, field_name if field_name else None,
                           FIELD_TYPES.get(field_name)))
    return result


def parse_workbook(file_content: bytes, filename: str = "") -> list[dict[str, Any]]:
    """解析 Excel 或 CSV 文件，返回行数据列表。第一行为表头，后续行为数据行。

    自动检测文件格式：PK 开头为 .xlsx，否则按 CSV 处理。
    """
    if file_content[:2] == b"PK":
        return _parse_xlsx(file_content)
    return _parse_csv(file_content)


def _parse_csv(file_content: bytes) -> list[dict[str, Any]]:
    """解析 CSV 文件"""
    text = file_content.decode("utf-8-sig").strip()
    reader = csv.reader(io.StringIO(text))
    all_rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not all_rows:
        return []

    headers = all_rows[0]
    col_map = _build_column_map(headers)

    rows = []
    for row in all_rows[1:]:
        item = {}
        for col_idx, field_name, cast_type in col_map:
            if field_name is None:
                continue
            cell_value = row[col_idx].strip() if col_idx < len(row) else ""
            if cell_value:
                try:
                    if cast_type is float:
                        cell_value = float(cell_value)
                except (ValueError, TypeError):
                    cell_value = None
            else:
                cell_value = None
            item[field_name] = cell_value
        rows.append(item)

    return rows


def _parse_xlsx(file_content: bytes) -> list[dict[str, Any]]:
    """解析 .xlsx 工作簿"""
    wb = openpyxl.load_workbook(io.BytesIO(file_content), data_only=True)
    ws = wb.active
    if ws is None:
        raise ValueError("工作簿中没有工作表")

    all_rows = list(ws.iter_rows(values_only=True))
    if not all_rows:
        return []

    headers = all_rows[0]
    col_map = _build_column_map(headers)

    rows = []
    for row in all_rows[1:]:
        if all(cell is None or (isinstance(cell, str) and cell.strip() == "") for cell in row):
            continue

        item = {}
        for col_idx, field_name, cast_type in col_map:
            if field_name is None:
                continue
            cell_value = row[col_idx] if col_idx < len(row) else None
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
    """按品名+规格+类别+材质查找已有物料，匹配返回 id，否则返回 None。

    匹配规则：先 strip 去空格，再用 ilike 大小写不敏感匹配。
    """
    if not name:
        return None
    name = name.strip()
    q = db.query(Item).filter(func.replace(Item.name, ' ', '') == name.replace(' ', ''), Item.is_active == True)
    if spec:
        spec = spec.strip()
        q = q.filter(func.replace(Item.spec, ' ', '') == spec.replace(' ', ''))
    if category:
        category = category.strip()
        q = q.filter(Item.category.ilike(category))
    if material:
        material = material.strip()
        q = q.filter(Item.material.ilike(material))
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

    max_code = db.query(func.max(Item.code)).filter(Item.code.like("IMP%")).scalar()
    if max_code:
        num = int(max_code[3:]) + 1
    else:
        num = 1
    code = f"IMP{num:04d}"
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
