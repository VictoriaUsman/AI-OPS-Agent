import json
from datetime import datetime
from sqlalchemy import (
    create_engine, Column, String, Boolean, Text, DateTime, Integer, Float,
)
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session
from config import settings


engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},  # SQLite-specific
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class OpsSession(Base):
    __tablename__ = "ops_sessions"

    id = Column(String, primary_key=True)
    request = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="planning")
    requires_approval = Column(Boolean, default=False)
    approved = Column(Boolean, default=False)
    approval_reason = Column(Text, nullable=True)
    planned_tasks = Column(Text, nullable=True)      # JSON list of TaskItem dicts
    results = Column(Text, nullable=True)            # JSON list of TaskResult dicts
    final_output = Column(Text, nullable=True)       # JSON
    errors = Column(Text, nullable=True)             # JSON list
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class OpsTaskRecord(Base):
    __tablename__ = "ops_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, nullable=False)
    task_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    tool = Column(String, nullable=False)
    parameters = Column(Text, nullable=True)  # JSON
    result = Column(Text, nullable=True)      # JSON
    success = Column(Boolean, nullable=True)
    error = Column(Text, nullable=True)
    executed_at = Column(DateTime, nullable=True)


class InvoiceRecord(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(String, unique=True, nullable=False)
    client_name = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="USD")
    description = Column(Text, nullable=True)
    status = Column(String, default="issued")
    session_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Helpers ─────────────────────────────────────────────────────────────────

def save_session(db: Session, session_id: str, request: str) -> OpsSession:
    record = OpsSession(id=session_id, request=request, status="planning")
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def update_session(db: Session, session_id: str, **kwargs) -> OpsSession:
    record = db.query(OpsSession).filter(OpsSession.id == session_id).first()
    if not record:
        raise ValueError(f"Session {session_id} not found")
    for key, value in kwargs.items():
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def get_session(db: Session, session_id: str) -> OpsSession | None:
    return db.query(OpsSession).filter(OpsSession.id == session_id).first()


def list_sessions(db: Session, limit: int = 20) -> list[OpsSession]:
    return (
        db.query(OpsSession)
        .order_by(OpsSession.created_at.desc())
        .limit(limit)
        .all()
    )
