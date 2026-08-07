from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional

class UserRegister(BaseModel):
    email: EmailStr
    phone: str = Field(..., min_length=10, max_length=20)
    password: str = Field(..., min_length=6)
    role: str = Field("DONOR", pattern=r"^(DONOR|REQUESTOR|ADMIN)$")

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    phone: str
    role: str
    is_active: bool

TokenResponse.model_rebuild()
