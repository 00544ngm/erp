from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.auth import hash_password, get_current_user, require_permission
from app.models import User, UserRole
from app.models.auth import Role, Permission, RolePermission
from app.schemas import MsgResponse, MsgIdResponse, DataResponse
from app.schemas.system import (
    UserCreate, UserUpdate, RoleCreate, RoleUpdate, RoleIdsUpdate, PermissionIdsUpdate,
    UserManageOut, RoleManageOut, PermissionOut,
)

router = APIRouter()


# ─── 用户管理 ──────────────────────────────────────────────

@router.get("/users", response_model=DataResponse[UserManageOut])
def list_users(db: Session = Depends(get_db), user: User = Depends(require_permission("system.user"))):
    users = db.query(User).options(joinedload(User.roles)).order_by(User.id).all()
    result = []
    for u in users:
        result.append({
            "id": u.id,
            "username": u.username,
            "display_name": u.display_name,
            "is_active": u.is_active,
            "roles": [{"id": ur.role.id, "name": ur.role.name, "code": ur.role.code} for ur in u.roles],
            "created_at": u.created_at,
        })
    return {"data": result}


@router.post("/users", status_code=201, response_model=MsgIdResponse)
def create_user(data: UserCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.user"))):
    exists = db.query(User).filter(User.username == data.username).first()
    if exists:
        raise HTTPException(400, "用户名已存在")
    db_user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        display_name=data.display_name or "",
        is_active=data.is_active,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return {"msg": "ok", "id": db_user.id}


@router.put("/users/{user_id}", response_model=MsgResponse)
def update_user(user_id: int, data: UserUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.user"))):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(404, "用户不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        if k == "password" and v:
            setattr(db_user, "password_hash", hash_password(v))
        elif k != "password":
            setattr(db_user, k, v)
    db.commit()
    return {"msg": "ok"}


@router.delete("/users/{user_id}", response_model=MsgResponse)
def delete_user(user_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("system.user"))):
    if user_id == user.id:
        raise HTTPException(400, "不能删除自己")
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(404, "用户不存在")
    db.delete(db_user)
    db.commit()
    return {"msg": "ok"}


@router.put("/users/{user_id}/roles", response_model=MsgResponse)
def set_user_roles(user_id: int, data: RoleIdsUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.user"))):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(404, "用户不存在")
    db.query(UserRole).filter(UserRole.user_id == user_id).delete()
    for rid in data.role_ids:
        db.add(UserRole(user_id=user_id, role_id=rid))
    db.commit()
    return {"msg": "ok"}


# ─── 角色管理 ──────────────────────────────────────────────

@router.get("/roles", response_model=DataResponse[RoleManageOut])
def list_roles(db: Session = Depends(get_db), user: User = Depends(require_permission("system.role"))):
    roles = db.query(Role).options(joinedload(Role.permissions)).order_by(Role.id).all()
    result = []
    for r in roles:
        result.append({
            "id": r.id,
            "name": r.name,
            "code": r.code,
            "description": r.description,
            "is_active": True if r.is_active is None else r.is_active,
            "permissions": [{"id": rp.permission.id, "code": rp.permission.code, "name": rp.permission.name} for rp in r.permissions],
        })
    return {"data": result}


@router.post("/roles", status_code=201, response_model=MsgIdResponse)
def create_role(data: RoleCreate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.role"))):
    exists = db.query(Role).filter(Role.code == data.code).first()
    if exists:
        raise HTTPException(400, "角色编码已存在")
    db_role = Role(name=data.name, code=data.code, description=data.description or "")
    db.add(db_role)
    db.commit()
    db.refresh(db_role)
    return {"msg": "ok", "id": db_role.id}


@router.put("/roles/{role_id}", response_model=MsgResponse)
def update_role(role_id: int, data: RoleUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.role"))):
    db_role = db.query(Role).filter(Role.id == role_id).first()
    if not db_role:
        raise HTTPException(404, "角色不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(db_role, k, v)
    db.commit()
    return {"msg": "ok"}


@router.delete("/roles/{role_id}", response_model=MsgResponse)
def delete_role(role_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("system.role"))):
    db_role = db.query(Role).filter(Role.id == role_id).first()
    if not db_role:
        raise HTTPException(404, "角色不存在")
    if db_role.code == "admin":
        raise HTTPException(400, "不能删除超级管理员角色")
    db.delete(db_role)
    db.commit()
    return {"msg": "ok"}


@router.put("/roles/{role_id}/permissions", response_model=MsgResponse)
def set_role_permissions(role_id: int, data: PermissionIdsUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("system.role"))):
    db_role = db.query(Role).filter(Role.id == role_id).first()
    if not db_role:
        raise HTTPException(404, "角色不存在")
    db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()
    for pid in data.permission_ids:
        db.add(RolePermission(role_id=role_id, permission_id=pid))
    db.commit()
    return {"msg": "ok"}


# ─── 权限查询 ──────────────────────────────────────────────

@router.get("/permissions", response_model=DataResponse[PermissionOut])
def list_permissions(db: Session = Depends(get_db), user: User = Depends(require_permission("system.role"))):
    perms = db.query(Permission).order_by(Permission.code).all()
    return {"data": [{"id": p.id, "code": p.code, "name": p.name} for p in perms]}
