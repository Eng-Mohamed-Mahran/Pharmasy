"""Core: settings, database engine/session and ORM models.

Stack: FastAPI + SQLAlchemy 2.0 + PostgreSQL 15 + PostGIS 3.
The geography column on pharmacies/warehouses is a GENERATED STORED column
(ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography) so the ORM never writes
it and every nearest-pharmacy query uses a real PostGIS index.
"""
import os
from datetime import datetime

from sqlalchemy import (Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, String, Text,
                        UniqueConstraint, create_engine, func)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://pharma@/pharmacy?host=/tmp&port=5433",
)
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-me-in-production")
JWT_ALG = "HS256"
JWT_TTL_HOURS = int(os.environ.get("JWT_TTL_HOURS", "12"))
CORS_ORIGINS = [o for o in os.environ.get("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o]

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=20, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


class Base(DeclarativeBase):
    pass


class Pharmacy(Base):
    __tablename__ = "pharmacies"
    id: Mapped[int] = mapped_column(primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(160))
    license_no: Mapped[str] = mapped_column(String(40), unique=True)
    governorate: Mapped[str] = mapped_column(String(60))
    city: Mapped[str] = mapped_column(String(60))
    address: Mapped[str] = mapped_column(String(200), default="")
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    phone: Mapped[str] = mapped_column(String(40), default="")
    open_hours: Mapped[str] = mapped_column(String(60), default="9:00 - 23:00")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Warehouse(Base):
    __tablename__ = "warehouses"
    id: Mapped[int] = mapped_column(primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(160))
    license_no: Mapped[str] = mapped_column(String(40), unique=True)
    governorate: Mapped[str] = mapped_column(String(60))
    city: Mapped[str] = mapped_column(String(60))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    phone: Mapped[str] = mapped_column(String(40), default="")


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(60), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))          # pharmacist | warehouse | admin
    pharmacy_id: Mapped[int | None] = mapped_column(ForeignKey("pharmacies.id"), nullable=True)
    warehouse_id: Mapped[int | None] = mapped_column(ForeignKey("warehouses.id"), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (CheckConstraint("role in ('pharmacist','warehouse','admin')", name="ck_user_role"),)


class Doctor(Base):
    __tablename__ = "doctors"
    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    license_no: Mapped[str] = mapped_column(String(40), unique=True)
    specialty: Mapped[str] = mapped_column(String(60), default="")
    clinic: Mapped[str] = mapped_column(String(120), default="")
    phone: Mapped[str] = mapped_column(String(40), default="")


class Drug(Base):
    __tablename__ = "drugs"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(80), unique=True)
    trade_ar: Mapped[str] = mapped_column(String(160))
    trade_en: Mapped[str] = mapped_column(String(200))
    ingredient: Mapped[str] = mapped_column(String(400))          # "paracetamol+caffeine"
    ingredient_label: Mapped[str] = mapped_column(Text, default="")
    strength: Mapped[str] = mapped_column(String(60), default="")
    form_en: Mapped[str] = mapped_column(String(40), default="")
    form_ar: Mapped[str] = mapped_column(String(40), default="")
    manufacturer: Mapped[str] = mapped_column(String(160), default="")
    drug_class: Mapped[str] = mapped_column(String(400), default="")
    price_egp: Mapped[float | None] = mapped_column(Float, nullable=True)
    legal_class: Mapped[str] = mapped_column(String(20), default="none")   # none|special|psychotropic|narcotic
    legal_label_ar: Mapped[str] = mapped_column(String(60), default="")
    valid_days: Mapped[int] = mapped_column(Integer, default=0)
    refills: Mapped[int] = mapped_column(Integer, default=0)
    rxcui: Mapped[str | None] = mapped_column(String(20), nullable=True)
    source: Mapped[str] = mapped_column(String(160), default="")


class DrugCatalog(Base):
    __tablename__ = "drug_catalog"
    id: Mapped[int] = mapped_column(primary_key=True)
    name_en: Mapped[str] = mapped_column(Text)
    name_ar: Mapped[str] = mapped_column(Text)
    name_en_norm: Mapped[str] = mapped_column(Text, index=True)
    name_ar_norm: Mapped[str] = mapped_column(Text, index=True)
    ingredient: Mapped[str] = mapped_column(Text, default="")
    manufacturer: Mapped[str] = mapped_column(Text, default="")
    drug_class: Mapped[str] = mapped_column(Text, default="")
    route: Mapped[str] = mapped_column(String(60), default="")
    price_egp: Mapped[float | None] = mapped_column(Float, nullable=True)


class Stock(Base):
    __tablename__ = "stock"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_type: Mapped[str] = mapped_column(String(12))      # pharmacy | warehouse
    owner_id: Mapped[int] = mapped_column(Integer)
    drug_id: Mapped[int] = mapped_column(ForeignKey("drugs.id"))
    qty: Mapped[int] = mapped_column(Integer, default=0)
    price_egp: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    __table_args__ = (UniqueConstraint("owner_type", "owner_id", "drug_id", name="uq_stock_owner_drug"),
                      CheckConstraint("qty >= 0", name="ck_stock_qty"))


class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    full_name: Mapped[str] = mapped_column(String(120))
    national_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    gender: Mapped[str] = mapped_column(String(10), default="male")
    birth_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    phone: Mapped[str] = mapped_column(String(40), default="")
    allergies: Mapped[list] = mapped_column(Text, default="[]")       # JSON list of ingredient keys
    chronic_meds: Mapped[list] = mapped_column(Text, default="[]")
    conditions: Mapped[list] = mapped_column(Text, default="[]")
    notes: Mapped[str] = mapped_column(Text, default="")


class Prescription(Base):
    __tablename__ = "prescriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True)
    qr_token: Mapped[str] = mapped_column(String(40), unique=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id"), nullable=True)
    doctor_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    doctor_license: Mapped[str | None] = mapped_column(String(40), nullable=True)
    signature_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(24), default="open")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    items: Mapped[list["PrescriptionItem"]] = relationship(back_populates="prescription",
                                                           cascade="all, delete-orphan", lazy="selectin")
    patient: Mapped[Patient] = relationship(lazy="joined")


class PrescriptionItem(Base):
    __tablename__ = "prescription_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    prescription_id: Mapped[int] = mapped_column(ForeignKey("prescriptions.id", ondelete="CASCADE"))
    drug_id: Mapped[int] = mapped_column(ForeignKey("drugs.id"))
    dose: Mapped[str] = mapped_column(String(160), default="")
    frequency: Mapped[str] = mapped_column(String(80), default="")
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    qty_prescribed: Mapped[int] = mapped_column(Integer)
    qty_dispensed: Mapped[int] = mapped_column(Integer, default=0)
    instructions: Mapped[str] = mapped_column(String(200), default="")
    prescription: Mapped[Prescription] = relationship(back_populates="items")
    drug: Mapped[Drug] = relationship(lazy="joined")
    __table_args__ = (CheckConstraint("qty_prescribed > 0", name="ck_item_qty"),
                      CheckConstraint("qty_dispensed >= 0", name="ck_item_disp"))


class Dispensing(Base):
    __tablename__ = "dispensings"
    id: Mapped[int] = mapped_column(primary_key=True)
    prescription_id: Mapped[int] = mapped_column(ForeignKey("prescriptions.id"))
    pharmacy_id: Mapped[int] = mapped_column(ForeignKey("pharmacies.id"))
    pharmacist_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(20), default="completed")
    total_egp: Mapped[float] = mapped_column(Float, default=0)
    note: Mapped[str] = mapped_column(Text, default="")
    idem_key: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)
    pharmacy: Mapped[Pharmacy] = relationship(lazy="joined")
    prescription: Mapped["Prescription"] = relationship(lazy="joined")
    items: Mapped[list["DispensingItem"]] = relationship(back_populates="dispensing",
                                                         cascade="all, delete-orphan", lazy="selectin")


class DispensingItem(Base):
    __tablename__ = "dispensing_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    dispensing_id: Mapped[int] = mapped_column(ForeignKey("dispensings.id", ondelete="CASCADE"))
    prescription_item_id: Mapped[int] = mapped_column(ForeignKey("prescription_items.id"))
    drug_id: Mapped[int] = mapped_column(ForeignKey("drugs.id"))
    qty: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Float, default=0)
    line_total: Mapped[float] = mapped_column(Float, default=0)
    dispensing: Mapped[Dispensing] = relationship(back_populates="items")
    drug: Mapped[Drug] = relationship(lazy="joined")


class StockMovement(Base):
    __tablename__ = "stock_movements"
    id: Mapped[int] = mapped_column(primary_key=True)
    drug_id: Mapped[int] = mapped_column(ForeignKey("drugs.id"))
    qty: Mapped[int] = mapped_column(Integer)
    from_type: Mapped[str | None] = mapped_column(String(12), nullable=True)
    from_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    to_type: Mapped[str | None] = mapped_column(String(12), nullable=True)
    to_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    kind: Mapped[str] = mapped_column(String(20))
    ref: Mapped[str] = mapped_column(String(80), default="")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    drug: Mapped[Drug] = relationship(lazy="joined")


class Interaction(Base):
    __tablename__ = "interactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    a_ingredient: Mapped[str] = mapped_column(String(120))
    b_ingredient: Mapped[str] = mapped_column(String(120))
    severity: Mapped[str] = mapped_column(String(12))
    text_en: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(200), default="")
    label_id: Mapped[str] = mapped_column(String(80), default="")
    __table_args__ = (UniqueConstraint("a_ingredient", "b_ingredient", name="uq_interaction_pair"),)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    pharmacy_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    action: Mapped[str] = mapped_column(String(60))
    entity: Mapped[str] = mapped_column(String(40), default="")
    entity_id: Mapped[str] = mapped_column(String(60), default="")
    detail: Mapped[str] = mapped_column(Text, default="")


class BlockedAttempt(Base):
    __tablename__ = "blocked_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    pharmacy_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prescription_id: Mapped[int | None] = mapped_column(ForeignKey("prescriptions.id"), nullable=True)
    reason: Mapped[str] = mapped_column(String(120))
    detail: Mapped[str] = mapped_column(Text, default="")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
