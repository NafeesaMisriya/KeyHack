import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Integer, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class Donation(Base):
    __tablename__ = "donations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    request_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("blood_requests.id", ondelete="SET NULL"), nullable=True)
    donor_id: Mapped[str] = mapped_column(String(36), ForeignKey("donors.id", ondelete="CASCADE"), nullable=False)
    units_donated: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="COMMITTED")  # COMMITTED | COMPLETED | VERIFIED | REJECTED
    donated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    verified_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    request = relationship("BloodRequest", back_populates="donations")
    donor = relationship("Donor", back_populates="donations")

    __table_args__ = (
        CheckConstraint("units_donated = 1", name="ck_donations_units_donated_one"),
    )
