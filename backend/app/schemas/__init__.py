from typing import Generic, TypeVar, Optional
from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


class StatusUpdate(BaseModel):
    status: str


# ─── 通用响应 ──────────────────────────────────────────

T = TypeVar("T")


class MsgResponse(BaseModel):
    msg: str


class MsgIdResponse(BaseModel):
    msg: str
    id: int


class StatusMsgResponse(BaseModel):
    msg: str
    status: str


class PaginatedResponse(BaseModel, Generic[T]):
    data: list[T]
    total: int


class DataResponse(BaseModel, Generic[T]):
    data: list[T]


class UserRoleBrief(BaseModel):
    id: int
    name: str
    code: str
