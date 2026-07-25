"""认证与权限测试"""

from app.models import User, UserRole
from app.auth import create_access_token, hash_password


class TestLogin:
    def test_login_success(self, client, db):
        """创建一个用户并测试登录"""
        admin_role = None
        from app.models.auth import Role, Permission, RolePermission

        # 创建 admin role 和用户
        admin_role = Role(name="admin", code="admin")
        db.add(admin_role)
        db.flush()

        user = User(
            username="admin",
            password_hash=hash_password("admin123"),
            display_name="系统管理员",
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_id=admin_role.id))
        db.commit()

        resp = client.post("/api/common/login", json={
            "username": "admin", "password": "admin123"
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client, db):
        from app.models.auth import Role
        role = Role(name="admin", code="admin")
        db.add(role)
        db.flush()
        user = User(
            username="admin",
            password_hash=hash_password("admin123"),
            display_name="admin",
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_id=role.id))
        db.commit()

        resp = client.post("/api/common/login", json={
            "username": "admin", "password": "wrong"
        })
        assert resp.status_code == 401
        assert "密码错误" in resp.json()["detail"]

    def test_login_nonexistent_user(self, client):
        resp = client.post("/api/common/login", json={
            "username": "nobody", "password": "anything"
        })
        assert resp.status_code == 401

    def test_login_empty_username(self, client):
        resp = client.post("/api/common/login", json={
            "username": "", "password": "admin123"
        })
        # 空用户名通过 Pydantic 校验，但 login 逻辑找不到用户返回 401
        assert resp.status_code == 401


class TestAuthMiddleware:
    def test_no_token(self, client):
        resp = client.get("/api/common/me")
        assert resp.status_code == 401

    def test_invalid_token(self, client):
        resp = client.get("/api/common/me", headers={
            "Authorization": "Bearer invalid_token_xxx"
        })
        assert resp.status_code == 401

    def test_valid_token(self, client, db, admin_user):
        token = create_access_token(data={"sub": str(admin_user.id)})
        headers = {"Authorization": f"Bearer {token}"}
        resp = client.get("/api/common/me", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == "admin"
        assert data["display_name"] == "系统管理员"


class TestPermissions:
    def test_admin_has_all_permissions(self, client, admin_headers):
        """admin 角色可以访问任何需要权限的接口"""
        resp = client.get("/api/finance/summary", headers=admin_headers)
        assert resp.status_code == 200

    def test_no_permission_returns_403(self, client, db):
        """创建无权限的普通用户，访问需要权限的接口应返回 403"""
        user = User(
            username="noperm",
            password_hash="abc",
            display_name="无权限用户",
            is_active=True,
        )
        db.add(user)
        db.commit()
        token = create_access_token(data={"sub": str(user.id)})
        headers = {"Authorization": f"Bearer {token}"}

        resp = client.get("/api/finance/summary", headers=headers)
        assert resp.status_code == 403

    def test_inactive_user_denied(self, client, db):
        """停用用户无法通过认证"""
        user = User(
            username="disabled",
            password_hash="abc",
            display_name="已停用",
            is_active=False,
        )
        db.add(user)
        db.commit()
        token = create_access_token(data={"sub": str(user.id)})
        headers = {"Authorization": f"Bearer {token}"}

        resp = client.get("/api/purchase/orders", headers=headers)
        assert resp.status_code == 401
