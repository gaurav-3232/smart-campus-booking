from pydantic import BaseModel
from typing import Literal, List, Optional
from typing import Any


class DepartmentAccessRule(BaseModel):
    mode: Literal["ALLOW_ALL", "RESTRICT"]
    department_ids: List[int]


class ApprovalRule(BaseModel):
    required_for_students: bool


class PriorityRule(BaseModel):
    staff_priority_boost: int = 0
    dept_owner_boost: int = 0


class PolicyRules(BaseModel):
    max_hours_per_user_per_week: Optional[int] = None
    department_access: Optional[DepartmentAccessRule] = None
    approval: Optional[ApprovalRule] = None
    priority: Optional[PriorityRule] = None
    
    
    

class PolicyCreate(BaseModel):
    scope: str  # GLOBAL / DEPARTMENT / RESOURCE_TYPE / RESOURCE
    scope_ref_id: int | None = None
    scope_ref_text: str | None = None
    rules: dict[str, Any]
    activate: bool = False


class PolicyOut(BaseModel):
    id: int
    scope: str
    scope_ref_id: int | None
    scope_ref_text: str | None
    version: int
    is_active: bool
    rules: dict[str, Any]
