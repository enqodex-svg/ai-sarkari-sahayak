import os, json
from datetime import datetime, timezone
from sqlalchemy import String, Text, Boolean, DateTime, ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

def _url():
    u = os.getenv("DATABASE_URL", "sqlite:///./sarkari.db")
    if u.startswith("postgres://"): u = "postgresql+psycopg://" + u[len("postgres://"):]
    elif u.startswith("postgresql://"): u = "postgresql+psycopg://" + u[len("postgresql://"):]
    return u

engine = create_engine(_url(), connect_args={"check_same_thread": False} if _url().startswith("sqlite") else {})
Session = sessionmaker(bind=engine, expire_on_commit=False)

class Base(DeclarativeBase): pass

def now(): return datetime.now(timezone.utc)

class Scheme(Base):
    __tablename__ = "schemes"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(300))
    hindi_name: Mapped[str] = mapped_column(String(300), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    department: Mapped[str] = mapped_column(String(300), default="")
    level: Mapped[str] = mapped_column(String(20), default="central")  # central|state
    states_json: Mapped[str] = mapped_column(Text, default='["ALL"]')
    category: Mapped[str] = mapped_column(String(80), default="general", index=True)
    eligibility_json: Mapped[str] = mapped_column(Text, default="{}")
    documents_json: Mapped[str] = mapped_column(Text, default="[]")
    benefits: Mapped[str] = mapped_column(Text, default="")
    procedure: Mapped[str] = mapped_column(Text, default="")
    application_url: Mapped[str] = mapped_column(String(500), default="")
    source_url: Mapped[str] = mapped_column(String(500), default="")
    last_verified: Mapped[str] = mapped_column(String(30), default="")
    verification_status: Mapped[str] = mapped_column(String(40), default="needs_reverification")
    version: Mapped[int] = mapped_column(default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

    def to_dict(self):
        return dict(id=self.id, slug=self.slug, name=self.name, hindi_name=self.hindi_name,
            description=self.description, department=self.department, level=self.level,
            states=json.loads(self.states_json or '["ALL"]'), category=self.category,
            eligibility=json.loads(self.eligibility_json or "{}"),
            documents=json.loads(self.documents_json or "[]"), benefits=self.benefits,
            procedure=self.procedure, application_url=self.application_url,
            source_url=self.source_url, last_verified=self.last_verified,
            verification_status=self.verification_status, version=self.version, is_active=self.is_active)

class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    scheme_id: Mapped[int] = mapped_column(ForeignKey("schemes.id"), nullable=True)
    actor: Mapped[str] = mapped_column(String(120), default="admin")
    action: Mapped[str] = mapped_column(String(80))
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Source(Base):
    __tablename__ = "sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(300))
    url: Mapped[str] = mapped_column(String(500), unique=True)
    content_hash: Mapped[str] = mapped_column(String(80), default="")
    last_checked: Mapped[str] = mapped_column(String(30), default="")
    status: Mapped[str] = mapped_column(String(40), default="approved")  # approved|changed_pending_review|failed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

def init_db():
    Base.metadata.create_all(engine)
