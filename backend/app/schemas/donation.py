from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class DonationCheckin(BaseModel):
    request_id: Optional[str] = None
    donor_id: str
    units_donated: int = Field(1, ge=1)

class DonationVerify(BaseModel):
    action: str = Field("VERIFY", pattern="^(VERIFY|REJECT)$")

class DonationOut(BaseModel):
    id: str
    request_id: Optional[str]
    donor_id: str
    units_donated: int
    status: str
    donated_at: datetime
    verified_at: Optional[datetime] = None

    class Config:
        from_attributes = True
