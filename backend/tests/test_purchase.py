"""采购单业务流测试"""

from app.models import User
from app.models.common import Supplier
from app.models.inventory import Item, Warehouse, StockEntry
from app.models.finance import Payable
from app.models.purchase import PurchaseOrder, PurchaseOrderItem
from datetime import date


def _create_supplier(db):
    s = Supplier(code="SUP001", name="测试供应商", contact_person="张三", contact_phone="13800138000")
    db.add(s)
    db.flush()
    return s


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


class TestPurchaseCreate:
    def test_create_order_with_items(self, client, db, admin_headers):
        supplier = _create_supplier(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "expected_date": "2026-07-15",
            "remark": "测试采购单",
            "items": [{
                "item_id": item.id,
                "warehouse_id": wh.id,
                "quantity": 10,
                "unit": "吨",
                "pricing_standard": "过磅",
                "total_weight": 10.5,
                "taxed_unit_price": 3800,
                "taxed_amount": 39900,
                "untaxed_unit_price": 3362.83,
                "untaxed_amount": 35309.72,
                "tax_amount": 4590.28,
                "contract_no": "HT2026-001",
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["order_no"].startswith("PO")
        assert data["total_amount"] == 39900
        assert data["status"] == "draft"
        assert len(data["items"]) == 1

    def test_create_order_auto_create_item(self, client, db, admin_headers):
        """当 item_id 为 None 时自动创建物料"""
        supplier = _create_supplier(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": None,
                "item_name": "H型钢",
                "item_spec": "300*300*10*15",
                "item_category": "型材",
                "item_material": "Q355B",
                "warehouse_id": wh.id,
                "quantity": 5,
                "unit": "吨",
                "taxed_amount": 50000,
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["total_amount"] == 50000

    def test_create_requires_supplier(self, client, admin_headers):
        payload = {
            "order_date": "2026-07-01",
            "items": []
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        assert resp.status_code == 422


class TestPurchaseStatusFlow:
    def test_confirm_order(self, client, db, admin_headers):
        supplier = _create_supplier(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "taxed_amount": 39900,
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]

        # 确认订单
        resp = client.put(f"/api/purchase/orders/{order_id}/status",
                          json={"status": "confirmed"}, headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "confirmed"

    def test_receive_order_creates_payable_and_stock(self, client, db, admin_headers):
        supplier = _create_supplier(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "total_weight": 10, "actual_weight": 10, "taxed_amount": 39900,
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]

        # 确认 → 入库
        client.put(f"/api/purchase/orders/{order_id}/status",
                   json={"status": "confirmed"}, headers=admin_headers)
        resp = client.put(f"/api/purchase/orders/{order_id}/status",
                          json={"status": "received"}, headers=admin_headers)
        assert resp.status_code == 200

        # 验证生成了应付款
        payable = db.query(Payable).filter(Payable.order_id == order_id).first()
        assert payable is not None
        assert payable.total_amount == 39900
        assert payable.balance == 39900
        assert payable.status == "unpaid"

        # 验证生成了入库库存记录
        entry = db.query(StockEntry).filter(
            StockEntry.ref_order_id == order_id,
            StockEntry.entry_type == "inbound"
        ).first()
        assert entry is not None
        assert entry.quantity == 10
        assert entry.item_id == item.id

    def test_receive_idempotent(self, client, db, admin_headers):
        """重复入库不会生成重复应付款和库存记录"""
        supplier = _create_supplier(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "taxed_amount": 39900,
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]
        client.put(f"/api/purchase/orders/{order_id}/status",
                   json={"status": "confirmed"}, headers=admin_headers)
        client.put(f"/api/purchase/orders/{order_id}/status",
                   json={"status": "received"}, headers=admin_headers)
        # 再次入库 — 后端禁止重复入库
        resp = client.put(f"/api/purchase/orders/{order_id}/status",
                          json={"status": "received"}, headers=admin_headers)
        assert resp.status_code == 400

        payable_count = db.query(Payable).filter(Payable.order_id == order_id).count()
        assert payable_count == 1

        entry_count = db.query(StockEntry).filter(
            StockEntry.ref_order_id == order_id
        ).count()
        assert entry_count == 1


class TestPurchaseEditDelete:
    def test_edit_draft_order(self, client, db, admin_headers):
        supplier = _create_supplier(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "taxed_amount": 39900,
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]

        # 编辑
        payload["remark"] = "修改后的备注"
        resp = client.put(f"/api/purchase/orders/{order_id}", json=payload, headers=admin_headers)
        assert resp.status_code == 200

    def test_cannot_edit_confirmed_order(self, client, db, admin_headers):
        supplier = _create_supplier(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "taxed_amount": 39900,
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]
        client.put(f"/api/purchase/orders/{order_id}/status",
                   json={"status": "confirmed"}, headers=admin_headers)

        resp = client.put(f"/api/purchase/orders/{order_id}", json=payload, headers=admin_headers)
        assert resp.status_code == 400
        assert "草稿" in resp.json()["detail"]

    def test_delete_draft_order(self, client, db, admin_headers):
        supplier = _create_supplier(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "taxed_amount": 39900,
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]

        resp = client.delete(f"/api/purchase/orders/{order_id}", headers=admin_headers)
        assert resp.status_code == 200
        assert db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).first() is None

    def test_cannot_delete_confirmed_order(self, client, db, admin_headers):
        supplier = _create_supplier(db)
        item = _create_item(db)
        wh = _create_warehouse(db)
        db.commit()

        payload = {
            "supplier_id": supplier.id,
            "order_date": "2026-07-01",
            "items": [{
                "item_id": item.id, "warehouse_id": wh.id,
                "quantity": 10, "unit": "吨", "taxed_amount": 39900,
            }]
        }
        resp = client.post("/api/purchase/orders", json=payload, headers=admin_headers)
        order_id = resp.json()["id"]
        client.put(f"/api/purchase/orders/{order_id}/status",
                   json={"status": "confirmed"}, headers=admin_headers)

        resp = client.delete(f"/api/purchase/orders/{order_id}", headers=admin_headers)
        assert resp.status_code == 400
