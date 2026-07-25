from pydantic import BaseModel
from datetime import date
from typing import Optional

from app.schemas import UserRoleBrief


class CustomerCreate(BaseModel):
    code: str
    name: str
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    credit_limit: Optional[float] = 0


class CustomerUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    credit_limit: Optional[float] = None


class CustomerOut(CustomerCreate):
    id: int
    is_active: bool

    model_config = {"from_attributes": True}


class SupplierCreate(BaseModel):
    code: str
    name: str
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None


class SupplierUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None


class SupplierOut(SupplierCreate):
    id: int
    is_active: bool

    model_config = {"from_attributes": True}


class DictEntryCreate(BaseModel):
    label: str
    sort_order: int = 0


class DictEntryUpdate(BaseModel):
    label: Optional[str] = None
    sort_order: Optional[int] = None


class DictEntryOut(BaseModel):
    id: int
    dict_type: str
    label: str
    sort_order: int
    is_active: bool
    model_config = {"from_attributes": True}


class DictSeedResponse(BaseModel):
    msg: str
    inserted: int
    reset: Optional[bool] = None


class UserProfile(BaseModel):
    id: int
    username: str
    display_name: str
    roles: list[UserRoleBrief]
    permissions: list[str] = []
