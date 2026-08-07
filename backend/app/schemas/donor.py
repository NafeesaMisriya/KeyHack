from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime

class DonorRegister(BaseModel):
    full_name: str
    blood_group: str = Field(..., pattern=r"^(A\+|A\-|B\+|B\-|AB\+|AB\-|O\+|O\-)$")
    latitude: float = 0.0
    longitude: float = 0.0
    address: str
    gov_id_type: str  # SSN, Aadhaar, Passport, etc.
    gov_id_number: str  # Plaintext submitted by user, will be regex validated and encrypted
    weight_kg: float = Field(65.0, ge=45.0)
    health_cert_url: Optional[str] = None

class DonorUpdateAvailability(BaseModel):
    is_available: bool

class DonorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    full_name: str
    blood_group: str
    latitude: float
    longitude: float
    address: str
    gov_id_type: str
    gov_id_number_masked: str  # e.g. "****1234"
    verification_status: str
    rejection_reason: Optional[str] = None
    is_available: bool
    weight_kg: float
    last_donation_date: Optional[datetime] = None
    next_eligible_date: Optional[datetime] = None
    last_broadcast_at: Optional[datetime] = None
    total_donations: int
    health_cert_url: Optional[str] = None
    created_at: datetime

class MatchDonorOut(BaseModel):
    donor_id: str
    full_name: str
    blood_group: str
    distance_km: float
    score: float
    last_donation_date: Optional[datetime] = None
    last_broadcast_at: Optional[datetime] = None
    total_donations: int

class DonorNotificationOut(BaseModel):
    id: str  # broadcast_log.id
    request_id: str
    donor_id: str
    patient_name: str
    blood_group: str
    units_needed: int
    units_fulfilled: int
    hospital_name: str
    urgency_level: str
    distance_km: float
    status: str  # SENT | SEEN | ACCEPTED | DECLINED | EXPIRED
    sent_at: datetime
    responded_at: Optional[datetime] = None
