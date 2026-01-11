from pydantic import BaseModel
from typing import Optional, Dict


class ResourceBase(BaseModel):
    name: str
    type: str
    location: Optional[str] = None
    capacity: Optional[int] = None
    department_id: Optional[int] = None
    requires_approval: bool = False
    extra: Dict = {}


class ResourceCreate(ResourceBase):
    pass


class ResourceUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    capacity: Optional[int] = None
    department_id: Optional[int] = None
    requires_approval: Optional[bool] = None
    is_active: Optional[bool] = None
    extra: Optional[Dict] = None


class ResourceResponse(ResourceBase):
    id: int
    is_active: bool

    class Config:
        from_attributes = True
