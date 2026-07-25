"""费用结算模块测试"""

from datetime import date
from app.models.common import Customer
from app.models.sale import SalesOrder, SalesOrderItem
from app.models.inventory import Item, Warehouse
from app.models.freight import FreightSettlement


_fs_counter = 0


def _create_delivered_order(db, customer=None):
    global _fs_counter
    _fs_counter += 1
    if customer is None:
        customer = Customer(code=f"FS_CUS_{_fs_counter}", name=f"结算客户{_fs_counter}")
        db.add(customer)
        db.flush()
    item = Item(code=f"FS_ITEM_{_fs_counter}", name="螺纹钢", spec="HRB400E 25*9m", category="建材", unit="吨")
    db.add(item)
    db.flush()
    wh = Warehouse(code=f"FS_WH_{_fs_counter}", name=f"测试仓库{_fs_counter}")
    db.add(wh)
    db.flush()
    order = SalesOrder(
        order_no=f"SO-FS-TEST-{_fs_counter:04d}",
        customer_id=customer.id,
        order_date=date(2026, 7, 1),
        status="delivered",
        total_amount=50000,
    )
    db.add(order)
    db.flush()
    db.add(SalesOrderItem(
        order_id=order.id, item_id=item.id, warehouse_id=wh.id,
        quantity=10, unit="吨", taxed_amount=50000,
    ))
    db.flush()
    return order


class TestFreightSettlementCreate:
    def test_create_settlement(self, client, db, admin_headers):
        order = _create_delivered_order(db)
        db.commit()

        payload = {
            "sales_order_id": order.id,
            "freight_cost": 2000,
            "other_cost": 500,
            "remark": "测试运费",
        }
        resp = client.post("/api/freight/settlements", json=payload, headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["freight_cost"] == 2000
        assert data["freight_tax"] == 180.0  # 2000 * 0.09
        assert data["freight_total"] == 2180.0  # 2000 * 1.09
        assert data["other_cost"] == 500
        assert data["other_tax"] == 45.0  # 500 * 0.09
        assert data["other_total"] == 545.0  # 500 * 1.09
        assert data["sales_order_id"] == order.id
        assert data["order_no"] == order.order_no

    def test_cannot_create_for_draft_order(self, client, db, admin_headers):
        customer = Customer(code="FS_CUS2", name="测试客户2")
        db.add(customer)
        db.flush()
        order = SalesOrder(
            order_no="SO-FS-DRAFT", customer_id=customer.id,
            order_date=date(2026, 7, 1), status="draft",
        )
        db.add(order)
        db.commit()

        resp = client.post("/api/freight/settlements", json={
            "sales_order_id": order.id, "freight_cost": 1000,
        }, headers=admin_headers)
        assert resp.status_code == 400
        assert "已发货" in resp.json()["detail"]

    def test_cannot_duplicate_settlement(self, client, db, admin_headers):
        order = _create_delivered_order(db)
        db.commit()

        payload = {"sales_order_id": order.id, "freight_cost": 1500}
        resp = client.post("/api/freight/settlements", json=payload, headers=admin_headers)
        assert resp.status_code == 200

        resp = client.post("/api/freight/settlements", json=payload, headers=admin_headers)
        assert resp.status_code == 400
        assert "已结算" in resp.json()["detail"]

    def test_settlement_requires_auth(self, client, db):
        order = _create_delivered_order(db)
        db.commit()

        resp = client.post("/api/freight/settlements", json={
            "sales_order_id": order.id, "freight_cost": 1000,
        })
        assert resp.status_code == 401


class TestFreightSettlementList:
    def test_list_settlements(self, client, db, admin_headers):
        order = _create_delivered_order(db)
        db.add(FreightSettlement(
            sales_order_id=order.id, freight_cost=1000, freight_tax=90,
            freight_total=1090, other_cost=200, other_tax=18, other_total=218,
        ))
        db.commit()

        resp = client.get("/api/freight/settlements", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert len(data["data"]) == 1
        assert data["data"][0]["freight_cost"] == 1000

    def test_search_by_order_no(self, client, db, admin_headers):
        order = _create_delivered_order(db)
        order.order_no = "SO-FS-SEARCH"
        db.add(FreightSettlement(
            sales_order_id=order.id, freight_cost=500, freight_tax=45, freight_total=545,
        ))
        c2 = Customer(code="FS_CUS3", name="客户3")
        db.add(c2)
        db.flush()
        order2 = _create_delivered_order(db, customer=c2)
        order2.order_no = "SO-FS-OTHER"
        db.add(order2)
        db.flush()
        db.add(FreightSettlement(
            sales_order_id=order2.id, freight_cost=300, freight_tax=27, freight_total=327,
        ))
        db.commit()

        resp = client.get("/api/freight/settlements?keyword=SEARCH", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["data"][0]["order_no"] == "SO-FS-SEARCH"


class TestFreightSettlementUpdate:
    def test_update_settlement(self, client, db, admin_headers):
        order = _create_delivered_order(db)
        s = FreightSettlement(
            sales_order_id=order.id, freight_cost=1000, freight_tax=90,
            freight_total=1090,
        )
        db.add(s)
        db.commit()

        resp = client.put(f"/api/freight/settlements/{s.id}", json={
            "freight_cost": 2500, "other_cost": 800,
        }, headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["freight_cost"] == 2500
        assert data["freight_tax"] == 225.0  # 2500 * 0.09
        assert data["freight_total"] == 2725.0
        assert data["other_cost"] == 800
        assert data["other_tax"] == 72.0

    def test_update_nonexistent(self, client, admin_headers):
        resp = client.put("/api/freight/settlements/99999", json={"freight_cost": 100},
                          headers=admin_headers)
        assert resp.status_code == 404


class TestFreightSettlementDelete:
    def test_delete_settlement(self, client, db, admin_headers):
        order = _create_delivered_order(db)
        s = FreightSettlement(
            sales_order_id=order.id, freight_cost=1000, freight_tax=90, freight_total=1090,
        )
        db.add(s)
        db.commit()

        resp = client.delete(f"/api/freight/settlements/{s.id}", headers=admin_headers)
        assert resp.status_code == 200

        assert db.query(FreightSettlement).filter(FreightSettlement.id == s.id).first() is None

    def test_delete_nonexistent(self, client, admin_headers):
        resp = client.delete("/api/freight/settlements/99999", headers=admin_headers)
        assert resp.status_code == 404


class TestAvailableOrders:
    def test_available_orders(self, client, db, admin_headers):
        order = _create_delivered_order(db)
        db.commit()

        resp = client.get("/api/freight/available-orders", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1
        ids = [o["id"] for o in data["data"]]
        assert order.id in ids

    def test_settled_order_not_available(self, client, db, admin_headers):
        order = _create_delivered_order(db)
        db.add(FreightSettlement(
            sales_order_id=order.id, freight_cost=100, freight_tax=9, freight_total=109,
        ))
        db.commit()

        resp = client.get("/api/freight/available-orders", headers=admin_headers)
        data = resp.json()
        ids = [o["id"] for o in data["data"]]
        assert order.id not in ids
