from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, func, update

from app.modules.auth.deps import get_db, require_role, get_current_user
from app.modules.policies.schemas import PolicyCreate, PolicyOut
from app.db.models import Policy

router = APIRouter(prefix="/policies", tags=["policies"])


@router.get(
    "",
    response_model=list[PolicyOut],
    dependencies=[Depends(require_role("ADMIN"))],
)
def list_policies(db: Session = Depends(get_db)):
    return list(
        db.scalars(
            select(Policy).order_by(
                Policy.scope,
                Policy.scope_ref_id,
                Policy.scope_ref_text,
                Policy.version.desc(),
            )
        ).all()
    )


@router.post(
    "",
    response_model=PolicyOut,
    dependencies=[Depends(require_role("ADMIN"))],
)
def create_policy(
    payload: PolicyCreate,
    db: Session = Depends(get_db),
    user_and_roles=Depends(get_current_user),
):
    user, _ = user_and_roles

    max_version = db.scalar(
        select(func.coalesce(func.max(Policy.version), 0)).where(
            Policy.scope == payload.scope,
            Policy.scope_ref_id.is_(payload.scope_ref_id),
            Policy.scope_ref_text.is_(payload.scope_ref_text),
        )
    )

    new_version = int(max_version) + 1

    pol = Policy(
        scope=payload.scope,
        scope_ref_id=payload.scope_ref_id,
        scope_ref_text=payload.scope_ref_text,
        version=new_version,
        is_active=False,
        rules=payload.rules,
        created_by=user.id,
    )

    db.add(pol)
    db.commit()
    db.refresh(pol)

    if payload.activate:
        _activate_policy(db, pol.id)

    db.refresh(pol)
    return pol


@router.post(
    "/{policy_id}/activate",
    response_model=PolicyOut,
    dependencies=[Depends(require_role("ADMIN"))],
)
def activate_policy(policy_id: int, db: Session = Depends(get_db)):
    return _activate_policy(db, policy_id)


def _activate_policy(db: Session, policy_id: int) -> Policy:
    pol = db.get(Policy, policy_id)
    if not pol:
        raise HTTPException(status_code=404, detail="Policy not found")

    # deactivate other active policies with same scope/ref
    db.execute(
        update(Policy)
        .where(
            Policy.scope == pol.scope,
            Policy.scope_ref_id.is_(pol.scope_ref_id),
            Policy.scope_ref_text.is_(pol.scope_ref_text),
            Policy.id != pol.id,
        )
        .values(is_active=False)
    )

    pol.is_active = True
    db.commit()
    db.refresh(pol)
    return pol
