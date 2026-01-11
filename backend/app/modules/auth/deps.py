from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.session import SessionLocal
from app.db.models import User, UserRole, Role

bearer = HTTPBearer()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> tuple[User, list[str]]:
    token = creds.credentials
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
        user_id = int(payload["sub"])
        roles = payload.get("roles", [])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token")

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User inactive or not found")
    return user, roles

def require_role(*allowed_roles: str):
    def checker(user_and_roles=Depends(get_current_user)):
        user, roles = user_and_roles

        if not any(role in roles for role in allowed_roles):
            raise HTTPException(status_code=403, detail="Forbidden")

        return True

    return checker

def require_any_role(*allowed_roles: str):
    def _guard(user_and_roles=Depends(get_current_user)):
        _, roles = user_and_roles
        if not any(r in roles for r in allowed_roles):
            raise HTTPException(status_code=403, detail="Forbidden")
        return True
    return _guard
