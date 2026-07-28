"""税收金额自动补算工具函数"""

TAX_RATE = 0.13


def calc_item_tax(item: object) -> None:
    """自动补算含税金额、不含税金额和税额

    当 taxed_amount 为空但有单价和重量时自动计算；
    当 untaxed_amount 为空但有 taxed_amount 时按 13% 税率推算；
    当 tax_amount 为空时自动补差。
    直接修改传入的 item 对象。
    """
    taxed = item.taxed_amount
    unit_price = item.taxed_unit_price
    weight = item.total_weight

    if taxed is None and unit_price is not None and weight is not None:
        item.taxed_amount = round(unit_price * weight, 2)
        taxed = item.taxed_amount

    if taxed is not None and item.untaxed_amount is None:
        item.untaxed_amount = round(taxed / (1 + TAX_RATE), 2)

    if item.taxed_amount is not None and item.untaxed_amount is not None and item.tax_amount is None:
        item.tax_amount = round(item.taxed_amount - item.untaxed_amount, 2)
