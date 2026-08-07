from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.user import User
from app.models.donor import Donor
from app.models.blood_request import BloodRequest
from app.models.broadcast_log import BroadcastLog
from app.schemas.donor import DonorRegister, DonorOut, DonorUpdateAvailability, DonorNotificationOut
from app.api.auth import get_current_user, require_role
from app.services.verification import validate_gov_id, mask_gov_id
from app.core.security import encrypt_gov_id, decrypt_gov_id
from app.services.geocoding import geocode_address_sync
from app.services.matching import is_donor_eligible_by_cooldown

router = APIRouter(prefix="/api/donors", tags=["Donors"])

def build_donor_out(donor: Donor) -> DonorOut:
    decrypted_id = decrypt_gov_id(donor.gov_id_number_enc)
    masked_id = mask_gov_id(decrypted_id)
    _, next_eligible = is_donor_eligible_by_cooldown(donor)
    return DonorOut(
        id=donor.id,
        user_id=donor.user_id,
        full_name=donor.full_name,
        blood_group=donor.blood_group,
        latitude=donor.latitude,
        longitude=donor.longitude,
        address=donor.address,
        gov_id_type=donor.gov_id_type,
        gov_id_number_masked=masked_id,
        verification_status=donor.verification_status,
        rejection_reason=donor.rejection_reason,
        is_available=donor.is_available,
        weight_kg=donor.weight_kg,
        last_donation_date=donor.last_donation_date,
        next_eligible_date=next_eligible,
        last_broadcast_at=donor.last_broadcast_at,
        total_donations=donor.total_donations,
        health_cert_url=donor.health_cert_url,
        created_at=donor.created_at
    )

@router.post("/register", response_model=DonorOut)
async def register_donor_profile(
    donor_in: DonorRegister,
    current_user: User = Depends(require_role(["DONOR", "ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Donor).where(Donor.user_id == current_user.id)
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing and not existing.is_deleted:
        raise HTTPException(status_code=400, detail="Donor profile already registered for this user")

    if not validate_gov_id(donor_in.gov_id_number):
        raise HTTPException(status_code=422, detail="Invalid Government ID format. Must be 8-16 alphanumeric characters or hyphens.")

    lat, lng = donor_in.latitude, donor_in.longitude
    if lat == 0.0 and lng == 0.0:
        coords = geocode_address_sync(donor_in.address)
        if not coords:
            raise HTTPException(
                status_code=400,
                detail="Unable to resolve address to geographic coordinates. Please use your device location or enter a valid street address."
            )
        lat, lng = coords

    gov_id_enc = encrypt_gov_id(donor_in.gov_id_number.strip().upper())

    if existing and existing.is_deleted:
        existing.full_name = donor_in.full_name
        existing.blood_group = donor_in.blood_group
        existing.latitude = lat
        existing.longitude = lng
        existing.address = donor_in.address
        existing.gov_id_type = donor_in.gov_id_type
        existing.gov_id_number_enc = gov_id_enc
        existing.verification_status = "PENDING"
        existing.rejection_reason = None
        existing.weight_kg = donor_in.weight_kg
        existing.health_cert_url = donor_in.health_cert_url
        existing.is_deleted = False
        await db.commit()
        await db.refresh(existing)
        return build_donor_out(existing)

    new_donor = Donor(
        user_id=current_user.id,
        full_name=donor_in.full_name,
        blood_group=donor_in.blood_group,
        latitude=lat,
        longitude=lng,
        address=donor_in.address,
        gov_id_type=donor_in.gov_id_type,
        gov_id_number_enc=gov_id_enc,
        verification_status="PENDING",
        weight_kg=donor_in.weight_kg,
        health_cert_url=donor_in.health_cert_url
    )
    db.add(new_donor)
    await db.commit()
    await db.refresh(new_donor)
    return build_donor_out(new_donor)

@router.get("/profile", response_model=DonorOut)
async def get_donor_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Donor).where(Donor.user_id == current_user.id, Donor.is_deleted == False)
    donor = (await db.execute(stmt)).scalar_one_or_none()
    if not donor:
        raise HTTPException(status_code=404, detail="Donor profile not found")
    return build_donor_out(donor)

@router.get("/me/notifications", response_model=List[DonorNotificationOut])
async def get_donor_notifications(
    current_user: User = Depends(require_role(["DONOR", "ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt_donor = select(Donor).where(Donor.user_id == current_user.id, Donor.is_deleted == False)
    donor = (await db.execute(stmt_donor)).scalar_one_or_none()
    if not donor:
        return []

    stmt_logs = (
        select(BroadcastLog, BloodRequest)
        .join(BloodRequest, BroadcastLog.request_id == BloodRequest.id)
        .where(BroadcastLog.donor_id == donor.id)
        .order_by(BroadcastLog.sent_at.desc())
    )
    result = await db.execute(stmt_logs)
    rows = result.all()

    notifications = []
    for log, req in rows:
        notifications.append(
            DonorNotificationOut(
                id=log.id,
                request_id=req.id,
                donor_id=donor.id,
                patient_name=req.patient_name,
                blood_group=req.blood_group,
                units_needed=req.units_needed,
                units_fulfilled=req.units_fulfilled,
                hospital_name=req.hospital_name,
                urgency_level=req.urgency_level,
                distance_km=round(log.distance_km, 2),
                status=log.status,
                sent_at=log.sent_at,
                responded_at=log.responded_at
            )
        )
    return notifications

@router.put("/availability", response_model=DonorOut)
async def update_availability(
    avail_in: DonorUpdateAvailability,
    current_user: User = Depends(require_role(["DONOR", "ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Donor).where(Donor.user_id == current_user.id, Donor.is_deleted == False)
    donor = (await db.execute(stmt)).scalar_one_or_none()
    if not donor:
        raise HTTPException(status_code=404, detail="Donor profile not found")
    
    donor.is_available = avail_in.is_available
    await db.commit()
    await db.refresh(donor)
    return build_donor_out(donor)

@router.delete("/account")
async def soft_delete_donor_account(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Donor).where(Donor.user_id == current_user.id)
    donor = (await db.execute(stmt)).scalar_one_or_none()
    if donor:
        donor.is_deleted = True
        donor.is_available = False
        donor.full_name = "Anonymized Donor"
        donor.address = "Anonymized"
        donor.gov_id_number_enc = encrypt_gov_id("ANONYMIZED")
    
    current_user.is_active = False
    await db.commit()
    return {"message": "Donor account successfully soft-deleted and anonymized"}
