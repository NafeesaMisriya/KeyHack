import os
from cryptography.fernet import Fernet

class Settings:
    PROJECT_NAME: str = "Blood Donor Network System"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./blood_donor.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-jwt-key-for-blood-donor-network-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # 32 url-safe base64-encoded bytes for Fernet
    FERNET_KEY: str = os.getenv("FERNET_KEY", "kGf68Z-V8l5G2nNf1N4_Z-y0Vp9x-T6yW0x7Y8z9A0B=")

    # Verification regex for Gov ID
    # Accepts standard SSN / Aadhaar / Passport formats (min 8 alphanumeric/hyphen)
    GOV_ID_REGEX: str = r"^[A-Z0-9\-]{8,16}$"

    # Emergency escalation settings
    EMERGENCY_ESCALATION_MINUTES: int = 20
    NORMAL_ESCALATION_HOURS: int = 2

settings = Settings()

# Generate valid fernet key if default is invalid
try:
    fernet_obj = Fernet(settings.FERNET_KEY.encode())
except Exception:
    default_key = Fernet.generate_key().decode()
    settings.FERNET_KEY = default_key
    fernet_obj = Fernet(default_key.encode())
