import re
from app.core.config import settings
from app.core.security import encrypt_gov_id, decrypt_gov_id

def validate_gov_id(gov_id_number: str) -> bool:
    if not gov_id_number:
        return False
    clean_id = gov_id_number.strip().upper()
    return bool(re.match(settings.GOV_ID_REGEX, clean_id))

def mask_gov_id(plain_or_decrypted_id: str) -> str:
    if not plain_or_decrypted_id or len(plain_or_decrypted_id) < 4:
        return "****"
    return "*" * (len(plain_or_decrypted_id) - 4) + plain_or_decrypted_id[-4:]
