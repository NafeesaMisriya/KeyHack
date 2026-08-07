from pydantic import BaseModel, Field
from typing import Optional
from app.schemas.request import BloodRequestOut

class EmergencyInitPayload(BaseModel):
    patient_name: str
    blood_group: str = Field(..., pattern=r"^(A\+|A\-|B\+|B\-|AB\+|AB\-|O\+|O\-)$")
    units_needed: int = Field(1, ge=1, le=20)
    hospital_name: str
    latitude: float = 0.0
    longitude: float = 0.0
    location_query: Optional[str] = None
    contact_phone: str = Field(..., min_length=8, max_length=20)

class EmergencyInitResponse(BaseModel):
    request_draft_id: str
    message: str
    dev_otp: Optional[str] = None  # Returned for easy testing during development

class EmergencyVerifyPayload(BaseModel):
    request_draft_id: str
    otp: str = Field(..., min_length=6, max_length=6)

class EmergencyVerifyResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    request: BloodRequestOut
    message: str
