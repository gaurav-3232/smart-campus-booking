from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.models import Policy, Resource, User


def deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def get_effective_policy(db: Session, user: User, resource: Resource) -> tuple[dict, list[int]]:
    """
    Precedence (highest wins):
      1) RESOURCE (resource.id)
      2) RESOURCE_TYPE (resource.type)
      3) DEPARTMENT (resource.department_id)
      4) GLOBAL
    """
    applied_ids: list[int] = []
    rules: dict = {}

    def apply(policy: Policy | None):
        nonlocal rules
        if policy:
            applied_ids.append(policy.id)
            rules = deep_merge(rules, policy.rules)

    # 4) GLOBAL
    global_pol = db.scalar(
        select(Policy).where(
            Policy.scope == "GLOBAL",
            Policy.is_active.is_(True),
            Policy.scope_ref_id.is_(None),
            Policy.scope_ref_text.is_(None),
        )
    )
    apply(global_pol)

    # 3) DEPARTMENT
    if resource.department_id is not None:
        dept_pol = db.scalar(
            select(Policy).where(
                Policy.scope == "DEPARTMENT",
                Policy.is_active.is_(True),
                Policy.scope_ref_id == resource.department_id,
            )
        )
        apply(dept_pol)

    # 2) RESOURCE_TYPE
    type_pol = db.scalar(
        select(Policy).where(
            Policy.scope == "RESOURCE_TYPE",
            Policy.is_active.is_(True),
            Policy.scope_ref_text == resource.type,
        )
    )
    apply(type_pol)

    # 1) RESOURCE
    res_pol = db.scalar(
        select(Policy).where(
            Policy.scope == "RESOURCE",
            Policy.is_active.is_(True),
            Policy.scope_ref_id == resource.id,
        )
    )
    apply(res_pol)

    return rules, applied_ids
