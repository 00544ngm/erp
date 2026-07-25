"""销售单业务流测试"""

from app.models.common import Customer
from app.models.inventory import Item, Warehouse, StockEntry
from app.models.finance import Receivable
from app.models.sale import SalesOrder, SalesOrderItem
from datetime import date


def _create_customer(db):
    c = Customer(code="CUS001", name="测试客户", contact_person="李四")
    db.add(c)
    db.flush()
    return c


def _create_item(db, code="ITEM001", name="螺纹钢", spec="HRB400E 25*9m"):
    item = Item(code=code, name=name, spec=spec, category="建材", material="Q235B", unit="吨")
    db.add(item)
    db.flush()
    return item


def _create_warehouse(db, code="WH01", name="主仓库"):
    wh = Warehouse(code=code, name=name)
    db.add(wh)
    db.flush()
    return wh


def _add_stock(db, item, warehouse, quantity=100):
    """为指定仓库添加库存"""
    entry = StockEntry(
        entry_no=f"TEST-IN-{item.id}-{warehouse.id}",
        entry_type="inbound",
        warehouse_id=warehouse.id,
        item_id=item.id,
        quantity=quantity,
        unit=item.unit,
    )
    db.add(entry)
    db.flush()


class TestSaleCreate:
    def test_create_order_with_items(self, client, db, admin_headers):
        customer = _create_customer(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "customer_id": customer.id,
            "order_date": "2026-07-01",
            "delivery_date": "2026-07-20",
            "remark": "测试销售单",
            "items": [{
                "item_id": item.id,
                "warehouse_id": wh.id,
                "quantity": 5,
                "unit": "吨",
                "pricing_standard": "理计",
                "total_weight": 5.2,
                "taxed_unit_price": 4200,
                "taxed_amount": 21840,
                "untaxed_unit_price": 3716.81,
                "untaxed_amount": 19327.41,
                "tax_amount": 2512.59,
                "contract_no": "XS2026-001",
            }]
        }
        resp = client.post("/api/sale/orders", json=payload, headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["order_no"].startswith("SO")
        assert data["total_amount"] == 21840
        assert data["status"] == "draft"
        assert len(data["items"]) == 1


class TestSaleStatusFlow:
    def test_deliver_order_checks_stock(self, client, db, admin_headers):
        """库存不足时发货应被拒绝"""
        customer = _create_customer(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "customer_id": customer.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 999, "unit": "吨", "total_weight": 999, "actual_weight": 999, "taxed_amount": 50000,
            }]
        }
        resp = client.post("/api/sale/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]

        client.put(f"/api/sale/orders/{order_id}/status",
                   json={"status": "confirmed"}, headers=admin_headers)
        resp = client.put(f"/api/sale/orders/{order_id}/status",
                          json={"status": "delivered"}, headers=admin_headers)
        assert resp.status_code == 400
        assert "库存不足" in resp.json()["detail"]

    def test_deliver_order_creates_receivable_and_outbound(self, client, db, admin_headers):
        customer = _create_customer(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        _add_stock(db, item, wh, 100)
        db.commit()

        payload = {
            "customer_id": customer.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "total_weight": 10, "actual_weight": 10, "taxed_amount": 42000,
            }]
        }
        resp = client.post("/api/sale/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]

        # 确认 → 发货
        client.put(f"/api/sale/orders/{order_id}/status",
                   json={"status": "confirmed"}, headers=admin_headers)
        resp = client.put(f"/api/sale/orders/{order_id}/status",
                          json={"status": "delivered"}, headers=admin_headers)
        assert resp.status_code == 200

        # 验证生成了应收款
        receivable = db.query(Receivable).filter(Receivable.order_id == order_id).first()
        assert receivable is not None
        assert receivable.total_amount == 42000
        assert receivable.balance == 42000
        assert receivable.status == "unpaid"

        # 验证生成了出库库存记录
        entry = db.query(StockEntry).filter(
            StockEntry.ref_order_id == order_id,
            StockEntry.entry_type == "outbound"
        ).first()
        assert entry is not None
        assert entry.quantity == -10  # 出库为负
        assert entry.item_id == item.id

    def test_deliver_idempotent(self, client, db, admin_headers):
        """重复发货不会生成重复应收和出库记录"""
        customer = _create_customer(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        _add_stock(db, item, wh, 100)
        db.commit()

        payload = {
            "customer_id": customer.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "taxed_amount": 42000,
            }]
        }
        resp = client.post("/api/sale/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]
        client.put(f"/api/sale/orders/{order_id}/status",
                   json={"status": "confirmed"}, headers=admin_headers)
        client.put(f"/api/sale/orders/{order_id}/status",
                   json={"status": "delivered"}, headers=admin_headers)
        resp = client.put(f"/api/sale/orders/{order_id}/status",
                          json={"status": "delivered"}, headers=admin_headers)
        assert resp.status_code == 400  # 后端禁止重复发货

        receivable_count = db.query(Receivable).filter(Receivable.order_id == order_id).count()
        assert receivable_count == 1

        outbound_count = db.query(StockEntry).filter(
            StockEntry.ref_order_id == order_id,
            StockEntry.entry_type == "outbound"
        ).count()
        assert outbound_count == 1
