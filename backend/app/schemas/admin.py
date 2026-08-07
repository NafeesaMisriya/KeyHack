from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class DonorVerifyAction(BaseModel):
    action: str  # APPROVE | REJECT
    rejection_reason: Optional[str] = None

class SystemTelemetry(BaseModel):
    total_users: int
    total_donors: int
    verified_donors: int
    pending_donors: int
    total_requests: int
    active_requests: int
    fulfilled_requests: int
    total_donations_completed: int
