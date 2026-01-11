from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.models import Resource
from app.modules.resources.schemas import (
    ResourceCreate,
    ResourceUpdate,
    ResourceResponse,
)
from app.modules.auth.deps import get_db, require_role

router = APIRouter(prefix="/resources", tags=["resources"])


# ✅ GET /resources (Student / Staff / Admin)
@router.get("", response_model=list[ResourceResponse])
def list_resources(
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
):
    stmt = select(Resource)
    if not include_inactive:
        stmt = stmt.where(Resource.is_active.is_(True))

    return db.scalars(stmt).all()


# ✅ GET /resources/{id} (Student / Staff / Admin)
@router.get("/{resource_id}", response_model=ResourceResponse)
def get_resource(
    resource_id: int,
    db: Session = Depends(get_db),
):
    resource = db.get(Resource, resource_id)
    if not resource or not resource.is_active:
        raise HTTPException(status_code=404, detail="Resource not found")
    return resource


# 🔐 POST /resources (Admin only)
@router.post(
    "",
    response_model=ResourceResponse,
    dependencies=[Depends(require_role("ADMIN"))],
)
def create_resource(
    payload: ResourceCreate,
    db: Session = Depends(get_db),
):
    resource = Resource(**payload.dict())
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource


# 🔐 PATCH /resources/{id} (Admin only)
@router.patch(
    "/{resource_id}",
    response_model=ResourceResponse,
    dependencies=[Depends(require_role("ADMIN"))],
)
def update_resource(
    resource_id: int,
    payload: ResourceUpdate,
    db: Session = Depends(get_db),
):
    resource = db.get(Resource, resource_id)
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")

    for key, value in payload.dict(exclude_unset=True).items():
        setattr(resource, key, value)

    db.commit()
    db.refresh(resource)
    return resource


# 🔐 POST /resources/{id}/deactivate (Admin only)
@router.post(
    "/{resource_id}/deactivate",
    dependencies=[Depends(require_role("ADMIN"))],
)
def deactivate_resource(
    resource_id: int,
    db: Session = Depends(get_db),
):
    resource = db.get(Resource, resource_id)
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")

    resource.is_active = False
    db.commit()
    return {"status": "deactivated"}
