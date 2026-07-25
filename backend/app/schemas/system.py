from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.schemas import UserRoleBrief


class UserCreate(BaseModel):
    username: str
    password: str
    display_name: Optional[str] = None
    is_active: bool = True


class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class RoleCreate(BaseModel):
    name: str
    code: str
    description: Optional[str] = None


class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class RoleIdsUpdate(BaseModel):
    role_ids: list[int]


class PermissionIdsUpdate(BaseModel):
    permission_ids: list[int]


# ── 响应模型 ──────────────────────────────────────────

class PermissionOut(BaseModel):
    id: int
    code: str
    name: str


class UserManageOut(BaseModel):
    id: int
    username: str
    display_name: str
    is_active: bool
    roles: list[UserRoleBrief]
    created_at: Optional[datetime] = None


class RoleManageOut(BaseModel):
    id: int
    name: str
    code: str
    description: Optional[str] = None
    is_active: bool
    permissions: list[PermissionOut]
