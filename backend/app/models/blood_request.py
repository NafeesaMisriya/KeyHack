import uuid
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import String, Float, Boolean, DateTime, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class BloodRequest(Base):
    __tablename__ = "blood_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    requestor_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    patient_name: Mapped[str] = mapped_column(String(255), nullable=False)
    blood_group: Mapped[str] = mapped_column(String(10), nullable=False)
    units_needed: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    units_committed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    units_fulfilled: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hospital_name: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    urgency_level: Mapped[str] = mapped_column(String(30), default="NORMAL")  # NORMAL | HIGH | CRITICAL_EMERGENCY
    status: Mapped[str] = mapped_column(String(20), default="OPEN")  # OPEN | IN_PROGRESS | FULFILLED | CANCELLED | EXPIRED
    emergency_activated: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_via: Mapped[str] = mapped_column(String(50), default="STANDARD", nullable=False)  # STANDARD | GUEST_EMERGENCY
    request_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)  # 5-min dedup hash
    version: Mapped[int] = mapped_column(Integer, default=1)  # optimistic lock safety net
    blood_needed_by: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)  # medical deadline
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    requestor = relationship("User", back_populates="blood_requests")
    broadcast_logs = relationship("BroadcastLog", back_populates="request")
    donations = relationship("Donation", back_populates="request")

    __table_args__ = (
        Index("idx_blood_requests_status_urgency", "status", "urgency_level"),
    )
