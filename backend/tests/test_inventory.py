"""库存/物料模块测试"""

from app.models.inventory import Item, Warehouse, StockEntry


class TestItems:
    def test_create_item(self, client, db, admin_headers):
        payload = {
            "code": "HRB400-25",
            "name": "螺纹钢",
            "category": "建材",
            "spec": "HRB400E 25*9m",
            "material": "Q235B",
            "unit": "吨",
            "theoretical_weight": 3.85,
        }
        resp = client.post("/api/inventory/items", json=payload, headers=admin_headers)
        assert resp.status_code == 201
        assert resp.json()["id"] is not None

    def test_create_duplicate_code(self, client, db, admin_headers):
        item = Item(code="DUP", name="重复", spec="X", unit="件")
        db.add(item)
        db.commit()

        resp = client.post("/api/inventory/items", json={
            "code": "DUP", "name": "另一个", "unit": "件"
        }, headers=admin_headers)
        assert resp.status_code == 400
        assert "已存在" in resp.json()["detail"]

    def test_list_items_with_pagination(self, client, db, admin_headers):
        for i in range(5):
            db.add(Item(code=f"IT{i:03d}", name=f"物料{i}", spec=f"规格{i}", unit="件"))
        db.commit()

        resp = client.get("/api/inventory/items?page=1&page_size=3", headers=admin_headers)
        data = resp.json()
        assert len(data["data"]) == 3
        assert data["total"] == 5

    def test_update_item(self, client, db, admin_headers):
        item = Item(code="UPD", name="原名", spec="原规格", unit="件")
        db.add(item)
        db.commit()

        resp = client.put(f"/api/inventory/items/{item.id}", json={
            "name": "新名", "spec": "新规格"
        }, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(item)
        assert item.name == "新名"
        assert item.spec == "新规格"

    def test_update_item_not_found(self, client, admin_headers):
        resp = client.put("/api/inventory/items/99999", json={"name": "不存在"},
                          headers=admin_headers)
        assert resp.status_code == 404

    def test_get_item_not_found(self, client, admin_headers):
        resp = client.get("/api/inventory/items/99999", headers=admin_headers)
        assert resp.status_code == 404


class TestWarehouses:
    def test_create_warehouse(self, client, db, admin_headers):
        resp = client.post("/api/inventory/warehouses", json={
            "code": "WH-A", "name": "A仓库", "address": "厂区1号"
        }, headers=admin_headers)
        assert resp.status_code == 201

    def test_list_warehouses(self, client, db, admin_headers):
        db.add(Warehouse(code="WH01", name="一号库"))
        db.add(Warehouse(code="WH02", name="二号库"))
        db.commit()

        resp = client.get("/api/inventory/warehouses", headers=admin_headers)
        assert len(resp.json()["data"]) == 2

    def test_delete_warehouse_with_stock(self, client, db, admin_headers):
        wh = Warehouse(code="WH-DEL", name="待删库")
        db.add(wh)
        db.flush()
        item = Item(code="IT-FOR-DEL", name="物料", unit="件")
        db.add(item)
        db.flush()
        db.add(StockEntry(
            entry_no="ST-FOR-DEL", entry_type="inbound",
            warehouse_id=wh.id, item_id=item.id, quantity=10, unit="件"
        ))
        db.commit()

        resp = client.delete(f"/api/inventory/warehouses/{wh.id}", headers=admin_headers)
        assert resp.status_code == 400
        assert "库存记录" in resp.json()["detail"]


class TestStock:
    def test_stock_query(self, client, db, admin_headers):
        wh = Warehouse(code="WH-S", name="库存库")
        db.add(wh)
        db.flush()
        item = Item(code="IT-S", name="库存物料", unit="件")
        db.add(item)
        db.flush()
        db.add(StockEntry(
            entry_no="ST-S-1", entry_type="inbound",
            warehouse_id=wh.id, item_id=item.id, quantity=50, unit="件"
        ))
        db.add(StockEntry(
            entry_no="ST-S-2", entry_type="outbound",
            warehouse_id=wh.id, item_id=item.id, quantity=-10, unit="件"
        ))
        db.commit()

        resp = client.get("/api/inventory/stock", headers=admin_headers)
        data = resp.json()["data"]
        assert len(data) == 1  # 聚合查询
        assert data[0]["quantity"] == 40  # 50 - 10 = 40

    def test_stock_transactions(self, client, db, admin_headers):
        wh = Warehouse(code="WH-TX", name="交易库")
        db.add(wh)
        db.flush()
        item = Item(code="IT-TX", name="交易物料", unit="件")
        db.add(item)
        db.flush()
        for i in range(3):
            db.add(StockEntry(
                entry_no=f"TX-{i}", entry_type="inbound",
                warehouse_id=wh.id, item_id=item.id, quantity=10, unit="件"
            ))
        db.commit()

        resp = client.get(f"/api/inventory/stock/transactions?item_id={item.id}", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["total"] == 3
