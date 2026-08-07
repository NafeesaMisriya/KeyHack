from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime

class BloodRequestCreate(BaseModel):
    patient_name: str
    blood_group: str = Field(..., pattern=r"^(A\+|A\-|B\+|B\-|AB\+|AB\-|O\+|O\-)$")
    units_needed: int = Field(1, ge=1, le=50)
    hospital_name: str
    latitude: float = 0.0
    longitude: float = 0.0
    urgency_level: str = Field("NORMAL", pattern=r"^(NORMAL|HIGH|CRITICAL_EMERGENCY)$")
    blood_needed_by: Optional[datetime] = None

class BroadcastRequestPayload(BaseModel):
    radius_km: Optional[float] = 10.0

class RespondBroadcastPayload(BaseModel):
    action: str = Field(..., pattern=r"^(ACCEPTED|DECLINED|SEEN)$")

class BloodRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    requestor_id: str
    patient_name: str
    blood_group: str
    units_needed: int
    units_committed: int = 0
    units_fulfilled: int
    hospital_name: str
    latitude: float
    longitude: float
    urgency_level: str
    status: str
    emergency_activated: bool
    requires_review: bool = False
    created_via: str = "STANDARD"
    version: int
    blood_needed_by: Optional[datetime] = None
    created_at: datetime
    expires_at: datetime
    priority_score: Optional[float] = None

class BroadcastLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    request_id: str
    donor_id: str
    donor_name: str
    blood_group: str
    distance_km: float
    status: str
    sent_at: datetime
    responded_at: Optional[datetime] = None
    accepted_at: Optional[datetime] = None
    checkin_deadline: Optional[datetime] = None
