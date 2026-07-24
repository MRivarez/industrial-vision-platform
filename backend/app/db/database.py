import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker


CURRENT_FILE_PATH = os.path.abspath(__file__)
# db -> app -> backend
BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(CURRENT_FILE_PATH)))
DATA_DIR = os.path.join(BACKEND_ROOT, "data_storage")
os.makedirs(DATA_DIR, exist_ok=True)

# 定义SQLite物理文件路径
SQLALCHEMY_DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'vision_platform.db')}"

# 初始化引擎。SQLite默认单线程，FastAPI多线程访问需设置check_same_thread=False
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# 初始化Session工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 依赖注入函数：供FastAPI路由获取数据库会话
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrate_nullable_columns():
    """将 audit_logs 的 image_id/previous_status/new_status 改为可空（SQLite 兼容）"""
    try:
        with engine.connect() as conn:
            # 获取表信息
            result = conn.execute(text("PRAGMA table_info(audit_logs)")).fetchall()
            cols = {row[1]: row for row in result}

            # 如果 image_id 已经是可空的，跳过
            if cols.get("image_id") and cols["image_id"][3] == 0:
                return

            # SQLite 不支持 ALTER COLUMN，需要重建表
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS audit_logs_new (
                    id INTEGER PRIMARY KEY,
                    image_id INTEGER REFERENCES image_records(id),
                    operator_id INTEGER NOT NULL REFERENCES users(id),
                    action VARCHAR(50) NOT NULL,
                    previous_status VARCHAR(20),
                    new_status VARCHAR(20),
                    remarks TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.execute(text("""
                INSERT INTO audit_logs_new SELECT * FROM audit_logs
            """))
            conn.execute(text("DROP TABLE audit_logs"))
            conn.execute(text("ALTER TABLE audit_logs_new RENAME TO audit_logs"))
            conn.commit()
            print("[DB Migration] audit_logs 表已更新（image_id/状态字段改为可空）")
    except Exception as e:
        # 表可能不存在（首次启动），忽略
        if "no such table" not in str(e).lower():
            print(f"[DB Migration] 跳过: {e}")


_migrate_nullable_columns()


def _migrate_image_display_name():
    """为既有资产补充可读展示名称，不影响内部批次追溯字段。"""
    try:
        with engine.connect() as conn:
            columns = {row[1] for row in conn.execute(text("PRAGMA table_info(image_records)")).fetchall()}
            if "display_name" not in columns:
                conn.execute(text("ALTER TABLE image_records ADD COLUMN display_name VARCHAR(180)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_image_records_display_name ON image_records(display_name)"))
            conn.execute(text("UPDATE image_records SET display_name = batch_number WHERE display_name IS NULL OR trim(display_name) = ''"))
            conn.commit()
    except Exception as exc:
        if "no such table" not in str(exc).lower():
            print(f"[DB Migration] display_name skipped: {exc}")


_migrate_image_display_name()
