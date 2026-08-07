import json
import uuid
import random
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func

from app.core.database import get_db
from app.models.user import User
from app.models.blood_request import BloodRequest
from app.models.broadcast_log import BroadcastLog
from app.models.otp_verification import OTPVerification
from app.schemas.emergency import (
    EmergencyInitPayload, EmergencyInitResponse, EmergencyVerifyPayload, EmergencyVerifyResponse
)
from app.schemas.request import BloodRequestOut
from app.core.security import hash_password, verify_password, create_access_token
from app.services.matching import find_matching_donors
from app.services.notifications import notification_provider
from app.api.requests import generate_request_hash
from app.services.geocoding import geocode_address_sync

router = APIRouter(prefix="/api/emergency", tags=["Emergency Fast-Path"])

@router.post("/request/init", response_model=EmergencyInitResponse)
async def init_emergency_request(
    payload: EmergencyInitPayload,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    now = datetime.now(timezone.utc)
    phone_clean = payload.contact_phone.strip()

    # Rate Limiting: Max 3 guest emergency requests per phone within 24h
    twenty_four_hours_ago = now - timedelta(hours=24)
    stmt_count = select(func.count(OTPVerification.id)).where(
        and_(
            OTPVerification.phone == phone_clean,
            OTPVerification.created_at >= twenty_four_hours_ago
        )
    )
    request_count = (await db.execute(stmt_count)).scalar() or 0
    if request_count >= 3:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Maximum 3 guest emergency requests per phone number within 24 hours."
        )

    # Generate 6-digit OTP (deterministic 123456 in dev/test or random 6-digit)
    otp_code = "123456" if phone_clean.startswith("+1555") or phone_clean == "+1234567890" else str(random.randint(100000, 999999))
    otp_hashed = hash_password(otp_code)

    latitude = payload.latitude
    longitude = payload.longitude
    location_query = (payload.location_query or payload.hospital_name).strip()

    if latitude == 0.0 and longitude == 0.0:
        coords = geocode_address_sync(location_query)
        if not coords:
            raise HTTPException(
                status_code=400,
                detail="Unable to resolve the supplied location to geographic coordinates. Please use your current location or enter a valid address."
            )
        latitude, longitude = coords

    draft_data = {
        "patient_name": payload.patient_name.strip(),
        "blood_group": payload.blood_group,
        "units_needed": payload.units_needed,
        "hospital_name": payload.hospital_name.strip(),
        "latitude": latitude,
        "longitude": longitude,
        "contact_phone": phone_clean
    }

    client_ip = request.client.host if request.client else None
    expires_at = now + timedelta(minutes=5)

    otp_record = OTPVerification(
        phone=phone_clean,
        otp_hash=otp_hashed,
        request_draft_json=json.dumps(draft_data),
        expires_at=expires_at,
        request_ip=client_ip,
        created_at=now
    )
    db.add(otp_record)
    await db.commit()
    await db.refresh(otp_record)

    return EmergencyInitResponse(
        request_draft_id=otp_record.id,
        message=f"OTP dispatched to {phone_clean}. Valid for 5 minutes.",
        dev_otp=otp_code
    )

@router.post("/request/verify", response_model=EmergencyVerifyResponse)
async def verify_emergency_request(
    payload: EmergencyVerifyPayload,
    db: AsyncSession = Depends(get_db)
):
    now = datetime.now(timezone.utc)

    stmt_otp = select(OTPVerification).where(OTPVerification.id == payload.request_draft_id)
    otp_record = (await db.execute(stmt_otp)).scalar_one_or_none()

    if not otp_record or otp_record.verified:
        raise HTTPException(status_code=404, detail="Invalid or expired request draft ID")

    expires_at_aware = otp_record.expires_at
    if expires_at_aware.tzinfo is None:
        expires_at_aware = expires_at_aware.replace(tzinfo=timezone.utc)

    if now > expires_at_aware:
        raise HTTPException(status_code=400, detail="OTP has expired. Please initiate a new emergency request.")

    if not verify_password(payload.otp, otp_record.otp_hash):
        raise HTTPException(status_code=400, detail="Invalid OTP code entered.")

    otp_record.verified = True
    draft_data = json.loads(otp_record.request_draft_json)
    phone_clean = draft_data["contact_phone"]

    # Provision Guest User if user with this phone doesn't exist
    stmt_user = select(User).where(User.phone == phone_clean)
    guest_user = (await db.execute(stmt_user)).scalar_one_or_none()

    if not guest_user:
        guest_email = f"guest_{phone_clean.replace('+', '').replace('-', '')}_{uuid.uuid4().hex[:6]}@bloodnet.org"
        guest_user = User(
            email=guest_email,
            phone=phone_clean,
            password_hash=hash_password(str(uuid.uuid4())),
            role="REQUESTOR",
            is_active=True,
            is_guest=True
        )
        db.add(guest_user)
        await db.flush()

    req_hash = generate_request_hash(guest_user.id, draft_data["patient_name"], draft_data["blood_group"])
    expires_at = now + timedelta(hours=24)

    new_request = BloodRequest(
        requestor_id=guest_user.id,
        patient_name=draft_data["patient_name"],
        blood_group=draft_data["blood_group"],
        units_needed=draft_data["units_needed"],
        units_fulfilled=0,
        hospital_name=draft_data["hospital_name"],
        latitude=draft_data["latitude"],
        longitude=draft_data["longitude"],
        urgency_level="CRITICAL_EMERGENCY",
        status="OPEN",
        emergency_activated=True,
        requires_review=True,
        created_via="GUEST_EMERGENCY",
        request_hash=req_hash,
        created_at=now,
        expires_at=expires_at
    )
    db.add(new_request)
    await db.commit()
    await db.refresh(new_request)

    # Immediate 25km Broadcast (Bypasses standard 10km step-up ladder)
    matches = await find_matching_donors(db, new_request, max_radius_km=25.0)
    notified_donor_user_ids = []
    notified_count = 0

    for donor, dist, score in matches:
        new_log = BroadcastLog(
            request_id=new_request.id,
            donor_id=donor.id,
            distance_km=dist,
            status="SENT",
            sent_at=now
        )
        db.add(new_log)
        donor.last_broadcast_at = now
        notified_donor_user_ids.append(donor.user_id)
        notified_count += 1

    await db.commit()

    if notified_count > 0:
        await notification_provider.send_broadcast_alert(
            notified_donor_user_ids,
            {
                "requestId": new_request.id,
                "bloodGroup": new_request.blood_group,
                "units": new_request.units_needed,
                "hospital": new_request.hospital_name,
                "urgency": new_request.urgency_level,
                "location": {"lat": new_request.latitude, "lng": new_request.longitude}
            }
        )

    # Generate access token so guest can instantly track live broadcast
    access_token = create_access_token({"sub": guest_user.id, "role": guest_user.role, "is_guest": True})

    return EmergencyVerifyResponse(
        access_token=access_token,
        request=BloodRequestOut.model_validate(new_request),
        message=f"Emergency request verified! Dispatched broadcast to {notified_count} matching donors within 25km radius."
    )
