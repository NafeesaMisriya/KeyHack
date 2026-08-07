import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Float, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class BroadcastLog(Base):
    __tablename__ = "broadcast_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("blood_requests.id", ondelete="CASCADE"), nullable=False)
    donor_id: Mapped[str] = mapped_column(String(36), ForeignKey("donors.id", ondelete="CASCADE"), nullable=False)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="SENT")  # SENT | SEEN | ACCEPTED_PENDING_DONATION | COMPLETED | DECLINED | NO_SHOW | SLOT_FILLED | EXPIRED
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    checkin_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    request = relationship("BloodRequest", back_populates="broadcast_logs")
    donor = relationship("Donor", back_populates="broadcast_logs")

    __table_args__ = (
        UniqueConstraint("request_id", "donor_id", name="uq_request_donor_broadcast"),
    )
