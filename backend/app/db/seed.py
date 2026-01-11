from sqlalchemy import select, func
from app.db.session import SessionLocal
from app.db.models import Role, User, UserRole, Policy
from app.core.security import hash_password

DEFAULT_ROLES = ["STUDENT", "STAFF", "ADMIN"]

def run():
    db = SessionLocal()
    try:
        # ---- seed roles ----
        for r in DEFAULT_ROLES:
            exists = db.scalar(select(Role).where(Role.name == r))
            if not exists:
                db.add(Role(name=r))
        db.commit()

        # ---- seed admin user ----
        admin_email = "admin@campus.example"
        admin = db.scalar(select(User).where(User.email == admin_email))
        if not admin:
            admin = User(
                email=admin_email,
                full_name="System Admin",
                password_hash=hash_password("Admin123!"),
                is_active=True,
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)

        # ---- assign ADMIN role ----
        admin_role = db.scalar(select(Role).where(Role.name == "ADMIN"))
        link = db.scalar(
            select(UserRole).where(
                UserRole.user_id == admin.id,
                UserRole.role_id == admin_role.id,
            )
        )
        if not link:
            db.add(UserRole(user_id=admin.id, role_id=admin_role.id))
            db.commit()

        print("Seed complete. Admin:", admin_email, "password: Admin123!")

        # =========================================================
        # ---- seed GLOBAL policy (v1) if none active ----
        # =========================================================
        active_global_policy = db.scalar(
            select(Policy).where(
                Policy.scope == "GLOBAL",
                Policy.is_active == True,
            )
        )

        if not active_global_policy:
            max_version = db.scalar(
                select(func.coalesce(func.max(Policy.version), 0)).where(
                    Policy.scope == "GLOBAL",
                    Policy.scope_ref_id.is_(None),
                    Policy.scope_ref_text.is_(None),
                )
            )

            global_policy = Policy(
                scope="GLOBAL",
                scope_ref_id=None,
                scope_ref_text=None,
                version=int(max_version) + 1,
                is_active=True,
                rules={
                    "max_hours_per_user_per_week": 6,
                    "approval": {
                        "required_for_students": True
                    },
                    "department_access": {
                        "mode": "ALLOW_ALL",
                        "department_ids": []
                    }
                },
                created_by=admin.id,
            )

            db.add(global_policy)
            db.commit()

            print("Seeded GLOBAL policy v1 (active)")

    finally:
        db.close()

if __name__ == "__main__":
    run()
