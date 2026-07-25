"""系统管理模块测试（用户/角色/权限/字典/客户/供应商）"""

from app.models import User, UserRole
from app.models.auth import Role, Permission, RolePermission
from app.models.common import DictEntry, Customer, Supplier
from app.models.audit import AuditLog
from app.auth import hash_password, create_access_token


# ─── 用户管理 ───────────────────────────────────────────────

class TestUserManagement:
    def test_list_users(self, client, admin_headers):
        resp = client.get("/api/system/users", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "data" in data
        assert len(data["data"]) >= 1

    def test_create_user(self, client, db, admin_headers):
        payload = {
            "username": "newuser",
            "password": "pass123",
            "display_name": "新用户",
            "is_active": True,
        }
        resp = client.post("/api/system/users", json=payload, headers=admin_headers)
        assert resp.status_code == 201
        assert resp.json()["id"] is not None

        user = db.query(User).filter(User.username == "newuser").first()
        assert user is not None
        assert user.display_name == "新用户"

    def test_create_duplicate_username(self, client, db, admin_headers):
        db.add(User(username="dup", password_hash="h", display_name="重复"))
        db.commit()

        resp = client.post("/api/system/users", json={
            "username": "dup", "password": "x",
        }, headers=admin_headers)
        assert resp.status_code == 400
        assert "已存在" in resp.json()["detail"]

    def test_update_user(self, client, db, admin_headers):
        user = User(username="oldname", password_hash=hash_password("old"), display_name="原名")
        db.add(user)
        db.commit()

        resp = client.put(f"/api/system/users/{user.id}", json={
            "display_name": "新名字", "is_active": False,
        }, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(user)
        assert user.display_name == "新名字"
        assert user.is_active is False

    def test_update_user_password(self, client, db, admin_headers):
        from app.auth import verify_password
        user = User(username="pwuser", password_hash=hash_password("oldpass"))
        db.add(user)
        db.commit()

        client.put(f"/api/system/users/{user.id}", json={
            "password": "newpass",
        }, headers=admin_headers)

        db.refresh(user)
        assert verify_password("newpass", user.password_hash)

    def test_delete_user(self, client, db, admin_headers):
        user = User(username="todelete", password_hash="h")
        db.add(user)
        db.commit()

        resp = client.delete(f"/api/system/users/{user.id}", headers=admin_headers)
        assert resp.status_code == 200
        assert db.query(User).filter(User.id == user.id).first() is None

    def test_cannot_delete_self(self, client, db, admin_user, admin_headers):
        resp = client.delete(f"/api/system/users/{admin_user.id}", headers=admin_headers)
        assert resp.status_code == 400
        assert "自己" in resp.json()["detail"]

    def test_update_nonexistent_user(self, client, admin_headers):
        resp = client.put("/api/system/users/99999", json={"display_name": "不存在"}, headers=admin_headers)
        assert resp.status_code == 404

    def test_delete_nonexistent_user(self, client, admin_headers):
        resp = client.delete("/api/system/users/99999", headers=admin_headers)
        assert resp.status_code == 404

    def test_set_user_roles(self, client, db, admin_headers):
        user = User(username="roleuser", password_hash="h")
        db.add(user)
        role = Role(name="测试角色", code="test_role")
        db.add(role)
        db.commit()

        resp = client.put(f"/api/system/users/{user.id}/roles", json={
            "role_ids": [role.id],
        }, headers=admin_headers)
        assert resp.status_code == 200

        ur = db.query(UserRole).filter(
            UserRole.user_id == user.id, UserRole.role_id == role.id
        ).first()
        assert ur is not None


# ─── 角色管理 ───────────────────────────────────────────────

class TestRoleManagement:
    def test_list_roles(self, client, admin_headers):
        resp = client.get("/api/system/roles", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["data"]) >= 1

    def test_create_role(self, client, db, admin_headers):
        resp = client.post("/api/system/roles", json={
            "name": "新角色", "code": "new_role", "description": "测试用",
        }, headers=admin_headers)
        assert resp.status_code == 201

        role = db.query(Role).filter(Role.code == "new_role").first()
        assert role is not None
        assert role.name == "新角色"

    def test_create_duplicate_role_code(self, client, db, admin_headers):
        db.add(Role(name="已存在", code="dup_role"))
        db.commit()

        resp = client.post("/api/system/roles", json={
            "name": "重复", "code": "dup_role",
        }, headers=admin_headers)
        assert resp.status_code == 400
        assert "已存在" in resp.json()["detail"]

    def test_update_role(self, client, db, admin_headers):
        role = Role(name="原名", code="upd_role", description="旧描述")
        db.add(role)
        db.commit()

        resp = client.put(f"/api/system/roles/{role.id}", json={
            "name": "改名", "description": "新描述",
        }, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(role)
        assert role.name == "改名"
        assert role.description == "新描述"

    def test_delete_role(self, client, db, admin_headers):
        role = Role(name="待删", code="del_role")
        db.add(role)
        db.commit()

        resp = client.delete(f"/api/system/roles/{role.id}", headers=admin_headers)
        assert resp.status_code == 200
        assert db.query(Role).filter(Role.id == role.id).first() is None

    def test_cannot_delete_admin_role(self, client, db, admin_headers):
        admin_role = db.query(Role).filter(Role.code == "admin").first()
        resp = client.delete(f"/api/system/roles/{admin_role.id}", headers=admin_headers)
        assert resp.status_code == 400
        assert "超级管理员" in resp.json()["detail"]

    def test_update_nonexistent_role(self, client, admin_headers):
        resp = client.put("/api/system/roles/99999", json={"name": "不存在"}, headers=admin_headers)
        assert resp.status_code == 404

    def test_delete_nonexistent_role(self, client, admin_headers):
        resp = client.delete("/api/system/roles/99999", headers=admin_headers)
        assert resp.status_code == 404

    def test_set_role_permissions(self, client, db, admin_headers):
        role = Role(name="权限角色", code="perm_role")
        db.add(role)
        perm = Permission(code="test.view", name="测试权限")
        db.add(perm)
        db.commit()

        resp = client.put(f"/api/system/roles/{role.id}/permissions", json={
            "permission_ids": [perm.id],
        }, headers=admin_headers)
        assert resp.status_code == 200

        rp = db.query(RolePermission).filter(
            RolePermission.role_id == role.id,
            RolePermission.permission_id == perm.id,
        ).first()
        assert rp is not None


# ─── 权限查询 ──────────────────────────────────────────────

class TestPermissionList:
    def test_list_permissions(self, client, admin_headers):
        resp = client.get("/api/system/permissions", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["data"]) >= 1
        codes = [p["code"] for p in data["data"]]
        assert "purchase.view" in codes
        assert "sale.create" in codes


# ─── 数据字典 ──────────────────────────────────────────────

class TestDictManagement:
    def test_list_dict(self, client, db, admin_headers):
        db.add(DictEntry(dict_type="test_type", label="测试项", sort_order=1))
        db.commit()

        resp = client.get("/api/common/dict/test_type", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["data"]) >= 1
        assert data["data"][0]["label"] == "测试项"

    def test_create_dict_entry(self, client, db, admin_headers):
        resp = client.post("/api/common/dict/material", json={
            "label": "新材质", "sort_order": 99,
        }, headers=admin_headers)
        assert resp.status_code == 201

        entry = db.query(DictEntry).filter(
            DictEntry.dict_type == "material", DictEntry.label == "新材质"
        ).first()
        assert entry is not None
        assert entry.sort_order == 99

    def test_update_dict_entry(self, client, db, admin_headers):
        entry = db.query(DictEntry).filter(DictEntry.dict_type == "category").first()
        if not entry:
            entry = DictEntry(dict_type="category", label="原值", sort_order=0)
            db.add(entry)
            db.commit()

        resp = client.put(f"/api/common/dict/category/{entry.id}", json={
            "label": "新值",
        }, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(entry)
        assert entry.label == "新值"

    def test_delete_dict_entry(self, client, db, admin_headers):
        entry = DictEntry(dict_type="temp", label="临时项", sort_order=0)
        db.add(entry)
        db.commit()

        resp = client.delete(f"/api/common/dict/temp/{entry.id}", headers=admin_headers)
        assert resp.status_code == 200
        assert db.query(DictEntry).filter(DictEntry.id == entry.id).first() is None

    def test_seed_dict(self, client, db, admin_headers):
        """测试字典预置数据接口"""
        resp = client.post("/api/common/dict/seed", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["inserted"] >= 0

    def test_seed_dict_reset(self, client, db, admin_headers):
        """测试字典预置数据 reset 功能"""
        client.post("/api/common/dict/seed", headers=admin_headers)
        orig_count = db.query(DictEntry).count()
        assert orig_count > 0

        resp = client.post("/api/common/dict/seed?reset=true", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["reset"] is True
        new_count = db.query(DictEntry).count()
        assert new_count == orig_count

    def test_dict_requires_auth(self, client):
        resp = client.get("/api/common/dict/unit")
        assert resp.status_code == 401


# ─── 权限校验 ──────────────────────────────────────────────

class TestSystemPermissions:
    def test_user_manage_requires_permission(self, client, db):
        user = User(username="noperm_sys", password_hash="h", is_active=True)
        db.add(user)
        db.commit()
        token = create_access_token(data={"sub": str(user.id)})
        headers = {"Authorization": f"Bearer {token}"}

        resp = client.get("/api/system/users", headers=headers)
        assert resp.status_code == 403

    def test_role_manage_requires_permission(self, client, db):
        user = User(username="noperm_role", password_hash="h", is_active=True)
        db.add(user)
        db.commit()
        token = create_access_token(data={"sub": str(user.id)})
        headers = {"Authorization": f"Bearer {token}"}

        resp = client.get("/api/system/roles", headers=headers)
        assert resp.status_code == 403


# ─── 客户管理 ──────────────────────────────────────────────

class TestCustomerManagement:
    def test_list_customers(self, client, db, admin_headers):
        db.add(Customer(code="C001", name="测试客户", contact_person="张三"))
        db.commit()

        resp = client.get("/api/common/customers", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1
        assert data["data"][0]["name"] == "测试客户"

    def test_create_customer(self, client, db, admin_headers):
        resp = client.post("/api/common/customers", json={
            "code": "C002", "name": "新客户", "contact_person": "李四",
        }, headers=admin_headers)
        assert resp.status_code == 201

        c = db.query(Customer).filter(Customer.code == "C002").first()
        assert c is not None
        assert c.name == "新客户"

    def test_update_customer(self, client, db, admin_headers):
        c = Customer(code="C003", name="原名")
        db.add(c)
        db.commit()

        resp = client.put(f"/api/common/customers/{c.id}", json={
            "name": "改名", "contact_person": "王五",
        }, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(c)
        assert c.name == "改名"

    def test_search_customers(self, client, db, admin_headers):
        db.add(Customer(code="C004", name="钢铁公司"))
        db.add(Customer(code="C005", name="贸易商行"))
        db.commit()

        resp = client.get("/api/common/customers?keyword=钢铁", headers=admin_headers)
        data = resp.json()
        assert data["total"] == 1
        assert data["data"][0]["name"] == "钢铁公司"

    def test_create_duplicate_customer_code(self, client, db, admin_headers):
        db.add(Customer(code="C006", name="已存在"))
        db.commit()

        resp = client.post("/api/common/customers", json={
            "code": "C006", "name": "重复",
        }, headers=admin_headers)
        assert resp.status_code == 400
        assert "已存在" in resp.json()["detail"]

    def test_update_nonexistent_customer(self, client, admin_headers):
        resp = client.put("/api/common/customers/99999", json={"name": "不存在"},
                          headers=admin_headers)
        assert resp.status_code == 404

    def test_update_customer_duplicate_code(self, client, db, admin_headers):
        db.add(Customer(code="C007", name="客户A"))
        db.add(Customer(code="C008", name="客户B"))
        db.commit()
        c = db.query(Customer).filter(Customer.code == "C008").first()

        resp = client.put(f"/api/common/customers/{c.id}", json={"code": "C007"},
                          headers=admin_headers)
        assert resp.status_code == 400
        assert "已存在" in resp.json()["detail"]


# ─── 供应商管理 ────────────────────────────────────────────

class TestSupplierManagement:
    def test_list_suppliers(self, client, db, admin_headers):
        db.add(Supplier(code="S001", name="测试供应商"))
        db.commit()

        resp = client.get("/api/common/suppliers", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["total"] >= 1

    def test_create_supplier(self, client, db, admin_headers):
        resp = client.post("/api/common/suppliers", json={
            "code": "S002", "name": "新供应商", "contact_person": "赵六",
        }, headers=admin_headers)
        assert resp.status_code == 201

        s = db.query(Supplier).filter(Supplier.code == "S002").first()
        assert s is not None
        assert s.name == "新供应商"

    def test_update_supplier(self, client, db, admin_headers):
        s = Supplier(code="S003", name="原名")
        db.add(s)
        db.commit()

        resp = client.put(f"/api/common/suppliers/{s.id}", json={
            "name": "新名",
        }, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(s)
        assert s.name == "新名"

    def test_create_duplicate_supplier_code(self, client, db, admin_headers):
        db.add(Supplier(code="S004", name="已存在"))
        db.commit()

        resp = client.post("/api/common/suppliers", json={
            "code": "S004", "name": "重复",
        }, headers=admin_headers)
        assert resp.status_code == 400
        assert "已存在" in resp.json()["detail"]

    def test_update_nonexistent_supplier(self, client, admin_headers):
        resp = client.put("/api/common/suppliers/99999", json={"name": "不存在"},
                          headers=admin_headers)
        assert resp.status_code == 404

    def test_update_supplier_duplicate_code(self, client, db, admin_headers):
        db.add(Supplier(code="S005", name="供应商A"))
        db.add(Supplier(code="S006", name="供应商B"))
        db.commit()
        s = db.query(Supplier).filter(Supplier.code == "S006").first()

        resp = client.put(f"/api/common/suppliers/{s.id}", json={"code": "S005"},
                          headers=admin_headers)
        assert resp.status_code == 400
        assert "已存在" in resp.json()["detail"]


# ─── 审计日志 ──────────────────────────────────────────────

class TestAuditLog:
    def test_list_logs(self, client, db, admin_headers):
        db.add(AuditLog(user_id=1, username="admin", action="create",
                        resource_type="sales_order", resource_id=1, detail="测试日志"))
        db.commit()

        resp = client.get("/api/audit/logs", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1
        assert data["data"][0]["detail"] == "测试日志"

    def test_filter_logs_by_resource_type(self, client, db, admin_headers):
        db.add(AuditLog(user_id=1, username="admin", action="create",
                        resource_type="purchase_order", detail="采购"))
        db.add(AuditLog(user_id=1, username="admin", action="create",
                        resource_type="sales_order", detail="销售"))
        db.commit()

        resp = client.get("/api/audit/logs?resource_type=purchase_order", headers=admin_headers)
        data = resp.json()
        assert data["total"] == 1
        assert data["data"][0]["detail"] == "采购"

    def test_audit_log_requires_permission(self, client, db):
        user = User(username="noperm_audit", password_hash="h", is_active=True)
        db.add(user)
        db.commit()
        token = create_access_token(data={"sub": str(user.id)})
        headers = {"Authorization": f"Bearer {token}"}

        resp = client.get("/api/audit/logs", headers=headers)
        assert resp.status_code == 403
