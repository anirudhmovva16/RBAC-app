"""Seed the database with demo accounts and default settings.

Run from the backend/ directory:  python seed.py
Idempotent — existing accounts (matched by email) are left untouched.
"""
from app.database import Base, SessionLocal, engine
from app.models import Role, Setting, Status, User
from app.security import hash_password

Base.metadata.create_all(bind=engine)

# (name, email, password, role, manager_email)
DEMO_USERS = [
    ("Sara Super", "superadmin@example.com", "Super@123", Role.SUPER_ADMIN, None),
    ("Adam Admin", "admin@example.com", "Admin@123", Role.ADMIN, None),
    ("Mary Manager", "manager@example.com", "Manager@123", Role.MANAGER, None),
    ("Uma User", "user@example.com", "User@123", Role.USER, "manager@example.com"),
    ("Ravi User", "user2@example.com", "User@123", Role.USER, "manager@example.com"),
    ("Nina NoTeam", "user3@example.com", "User@123", Role.USER, None),
]

DEFAULT_SETTINGS = {
    "site_name": "RBAC Demo Platform",
    "allow_self_registration": "false",
    "session_timeout_minutes": "30",
    "maintenance_mode": "false",
}


def main():
    db = SessionLocal()
    try:
        created = {}
        for name, email, pw, role, _ in DEMO_USERS:
            existing = db.query(User).filter(User.email == email).first()
            if existing:
                created[email] = existing
                print(f"= exists  {email} ({role.value})")
                continue
            u = User(
                name=name, email=email, password_hash=hash_password(pw),
                role=role, status=Status.ACTIVE,
            )
            db.add(u)
            db.flush()
            created[email] = u
            print(f"+ created {email} ({role.value})  password={pw}")

        # Link team members to their manager.
        for name, email, pw, role, mgr_email in DEMO_USERS:
            if mgr_email and created[email].manager_id is None:
                created[email].manager_id = created[mgr_email].id

        for key, value in DEFAULT_SETTINGS.items():
            if not db.query(Setting).filter(Setting.key == key).first():
                db.add(Setting(key=key, value=value))

        db.commit()
        print("\nSeed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
