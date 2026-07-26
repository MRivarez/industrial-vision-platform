import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.database import SessionLocal, engine
from app.db.models import Base, User, UserRole
from app.api.v1_auth import get_password_hash

DEFAULT_USERS = (
    ("operator", "operator123", UserRole.OPERATOR),
    ("auditor", "auditor123", UserRole.AUDITOR),
    ("admin", "admin123", UserRole.ADMIN),
)


def seed_default_users(db) -> list[str]:
    """Seed the requested demo accounts only when the user table is empty."""
    if db.query(User).first() is not None:
        return []
    for username, password, role in DEFAULT_USERS:
        db.add(User(
            username=username,
            hashed_password=get_password_hash(password),
            role=role,
            is_active=True,
        ))
    db.commit()
    return [username for username, _, _ in DEFAULT_USERS]


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        created = seed_default_users(db)
    finally:
        db.close()
    if created:
        print("Initial demo accounts created: operator, auditor, admin")
    else:
        print("Existing users found; default accounts were not changed.")

if __name__ == "__main__":
    init_db()
