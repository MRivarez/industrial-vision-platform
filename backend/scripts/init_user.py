import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.database import SessionLocal, Base, engine
from app.db.models import User, UserRole
from app.api.v1_auth import get_password_hash

def init_db():
    # 确保表结构存在
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # 创建业务员 (Operator)
    if not db.query(User).filter(User.username == "operator1").first():
        op = User(
            username="operator1",
            hashed_password=get_password_hash("123456"),
            role=UserRole.OPERATOR,
            is_active=True
        )
        db.add(op)

    # 创建质检审计员 (Auditor)
    if not db.query(User).filter(User.username == "admin1").first():
        ad = User(
            username="admin1",
            hashed_password=get_password_hash("123456"),
            role=UserRole.AUDITOR,
            is_active=True
        )
        db.add(ad)

    db.commit()
    db.close()
    print("✅ 初始账号注入成功！\n业务员账号: operator1 / 123456\n审计员账号: admin1 / 123456")

if __name__ == "__main__":
    init_db()