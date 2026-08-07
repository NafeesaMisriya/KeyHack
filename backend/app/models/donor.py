import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Float, Boolean, DateTime, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class Donor(Base):
    __tablename__ = "donors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    blood_group: Mapped[str] = mapped_column(String(10), nullable=False)  # A+, A-, B+, B-, AB+, AB-, O+, O-
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    gov_id_type: Mapped[str] = mapped_column(String(50), nullable=False)
    gov_id_number_enc: Mapped[str] = mapped_column(String(500), nullable=False)  # Fernet encrypted at rest
    verification_status: Mapped[str] = mapped_column(String(20), default="PENDING")  # PENDING | VERIFIED | REJECTED
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False, default=65.0)
    last_donation_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_broadcast_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    total_donations: Mapped[int] = mapped_column(Integer, default=0)
    health_cert_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="donor_profile")
    broadcast_logs = relationship("BroadcastLog", back_populates="donor")
    donations = relationship("Donation", back_populates="donor")

    __table_args__ = (
        Index("idx_donors_matching", "blood_group", "is_available", "verification_status"),
        Index("idx_donors_lat_lng", "latitude", "longitude"),
    )
