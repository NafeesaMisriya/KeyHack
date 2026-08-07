from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from app.core.database import get_db
from app.models.user import User
from app.models.donor import Donor
from app.models.blood_request import BloodRequest
from app.models.donation import Donation
from app.models.broadcast_log import BroadcastLog
from app.schemas.admin import DonorVerifyAction, SystemTelemetry
from app.schemas.donor import DonorOut
from app.schemas.request import BloodRequestOut
from app.api.auth import require_role
from app.core.security import decrypt_gov_id
from app.services.verification import mask_gov_id
from app.services.notifications import notification_provider
from app.services.matching import priority_score, find_matching_donors

router = APIRouter(prefix="/api/admin", tags=["Admin"])

@router.get("/pending-donors", response_model=List[dict])
async def list_pending_donors(
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Donor).where(Donor.verification_status == "PENDING", Donor.is_deleted == False)
    result = await db.execute(stmt)
    pending_donors = result.scalars().all()

    output = []
    for d in pending_donors:
        decrypted_gov_id = decrypt_gov_id(d.gov_id_number_enc)
        output.append({
            "id": d.id,
            "user_id": d.user_id,
            "full_name": d.full_name,
            "blood_group": d.blood_group,
            "address": d.address,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "gov_id_type": d.gov_id_type,
            "gov_id_number_decrypted": decrypted_gov_id,
            "verification_status": d.verification_status,
            "weight_kg": d.weight_kg,
            "created_at": d.created_at
        })
    return output

@router.get("/guest-requests", response_model=List[BloodRequestOut])
async def list_guest_emergency_requests(
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Review queue for guest emergency requests created via phone OTP.
    """
    stmt = select(BloodRequest).where(BloodRequest.requires_review == True).order_by(BloodRequest.created_at.desc())
    result = await db.execute(stmt)
    requests = result.scalars().all()
    return [BloodRequestOut.model_validate(r) for r in requests]

@router.post("/guest-requests/{request_id}/flag-abuse")
async def flag_guest_request_abuse(
    request_id: str,
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Flags abusive guest emergency request, cancels request mid-flight, and deactivates guest account.
    """
    stmt = select(BloodRequest).where(BloodRequest.id == request_id)
    req = (await db.execute(stmt)).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    req.status = "CANCELLED"
    req.requires_review = False

    stmt_user = select(User).where(User.id == req.requestor_id)
    user = (await db.execute(stmt_user)).scalar_one_or_none()
    if user:
        user.is_active = False

    await db.commit()

    return {"message": f"Guest request {request_id} flagged as abuse. Request cancelled and guest user deactivated."}

@router.post("/verify-donor/{donor_id}")
async def verify_donor_action(
    donor_id: str,
    action_in: DonorVerifyAction,
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Donor).where(Donor.id == donor_id)
    donor = (await db.execute(stmt)).scalar_one_or_none()
    if not donor:
        raise HTTPException(status_code=404, detail="Donor profile not found")

    if action_in.action == "APPROVE":
        donor.verification_status = "VERIFIED"
        donor.rejection_reason = None
    elif action_in.action == "REJECT":
        donor.verification_status = "REJECTED"
        donor.rejection_reason = action_in.rejection_reason or "Document verification failed"
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Must be 'APPROVE' or 'REJECT'")

    await db.commit()
    await db.refresh(donor)
    return {
        "message": f"Donor {donor.full_name} verification status set to {donor.verification_status}",
        "donor_id": donor.id,
        "verification_status": donor.verification_status
    }

@router.post("/emergency-escalate/{request_id}")
async def emergency_escalate(
    request_id: str,
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(BloodRequest).where(BloodRequest.id == request_id)
    req = (await db.execute(stmt)).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    req.emergency_activated = True
    req.urgency_level = "CRITICAL_EMERGENCY"
    await db.commit()
    await db.refresh(req)

    # Fire escalation Socket.IO alert
    await notification_provider.send_escalation_alert({
        "requestId": req.id,
        "patientName": req.patient_name,
        "bloodGroup": req.blood_group,
        "reason": "Manually escalated by Admin"
    })

    # Auto-broadcast to matching donors within 25km immediately
    now = datetime.now(timezone.utc)
    matches = await find_matching_donors(db, req, max_radius_km=25.0)
    notified_donor_user_ids = []
    notified_count = 0
    for donor, dist, score in matches:
        stmt_log = select(BroadcastLog).where(
            and_(BroadcastLog.request_id == req.id, BroadcastLog.donor_id == donor.id)
        )
        existing_log = (await db.execute(stmt_log)).scalar_one_or_none()
        if not existing_log:
            new_log = BroadcastLog(
                request_id=req.id,
                donor_id=donor.id,
                distance_km=dist,
                status="SENT",
                sent_at=now
            )
            db.add(new_log)
            donor.last_broadcast_at = now
            notified_donor_user_ids.append(donor.user_id)
            notified_count += 1
    if notified_count > 0:
        await db.commit()
        await notification_provider.send_broadcast_alert(
            notified_donor_user_ids,
            {
                "requestId": req.id,
                "bloodGroup": req.blood_group,
                "units": max(req.units_needed - req.units_committed - req.units_fulfilled, 0),
                "hospital": req.hospital_name,
                "urgency": "CRITICAL_EMERGENCY",
                "location": {"lat": req.latitude, "lng": req.longitude}
            }
        )

    return {
        "message": f"Request {request_id} escalated to CRITICAL_EMERGENCY",
        "auto_broadcast_sent_to": notified_count
    }

@router.get("/telemetry", response_model=SystemTelemetry)
async def get_system_telemetry(
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0
    total_donors = (await db.execute(select(func.count(Donor.id)).where(Donor.is_deleted == False))).scalar() or 0
    verified_donors = (await db.execute(select(func.count(Donor.id)).where(Donor.verification_status == "VERIFIED", Donor.is_deleted == False))).scalar() or 0
    pending_donors = (await db.execute(select(func.count(Donor.id)).where(Donor.verification_status == "PENDING", Donor.is_deleted == False))).scalar() or 0
    total_requests = (await db.execute(select(func.count(BloodRequest.id)))).scalar() or 0
    active_requests = (await db.execute(select(func.count(BloodRequest.id)).where(BloodRequest.status.in_(["OPEN", "IN_PROGRESS"])))).scalar() or 0
    fulfilled_requests = (await db.execute(select(func.count(BloodRequest.id)).where(BloodRequest.status == "FULFILLED"))).scalar() or 0
    total_donations_completed = (await db.execute(select(func.count(Donation.id)).where(Donation.status == "VERIFIED"))).scalar() or 0

    return SystemTelemetry(
        total_users=total_users,
        total_donors=total_donors,
        verified_donors=verified_donors,
        pending_donors=pending_donors,
        total_requests=total_requests,
        active_requests=active_requests,
        fulfilled_requests=fulfilled_requests,
        total_donations_completed=total_donations_completed
    )

@router.get("/requests")
async def list_admin_requests(
    status: Optional[str] = None,
    emergency_activated: Optional[bool] = None,
    page: int = 1,
    page_size: int = 25,
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(BloodRequest)
    if status:
        status_list = [s.strip() for s in status.split(",") if s.strip()]
        stmt = stmt.where(BloodRequest.status.in_(status_list))
    if emergency_activated is not None:
        stmt = stmt.where(BloodRequest.emergency_activated == emergency_activated)

    total_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(total_stmt)).scalar() or 0

    stmt = stmt.order_by(BloodRequest.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    results = (await db.execute(stmt)).scalars().all()

    items = []
    for r in results:
        data = BloodRequestOut.model_validate(r)
        data.priority_score = round(priority_score(r), 1)
        items.append(data.model_dump())

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@router.get("/broadcasts")
async def list_admin_broadcasts(
    since: Optional[str] = None,
    page: int = 1,
    page_size: int = 25,
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    from app.models.broadcast_log import BroadcastLog
    stmt = select(BroadcastLog, Donor).join(Donor, BroadcastLog.donor_id == Donor.id)

    total_stmt = select(func.count(BroadcastLog.id))
    total = (await db.execute(total_stmt)).scalar() or 0

    stmt = stmt.order_by(BroadcastLog.sent_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).all()

    items = []
    for log, donor in rows:
        items.append({
            "id": log.id,
            "request_id": log.request_id,
            "donor_id": log.donor_id,
            "donor_name": donor.full_name,
            "blood_group": donor.blood_group,
            "distance_km": round(log.distance_km, 2),
            "status": log.status,
            "sent_at": log.sent_at.isoformat() if log.sent_at else None,
            "responded_at": log.responded_at.isoformat() if log.responded_at else None,
            "accepted_at": log.accepted_at.isoformat() if log.accepted_at else None,
            "checkin_deadline": log.checkin_deadline.isoformat() if log.checkin_deadline else None,
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@router.get("/donations")
async def list_admin_donations(
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 25,
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Donation, Donor).join(Donor, Donation.donor_id == Donor.id)
    if status:
        stmt = stmt.where(Donation.status == status)

    total_stmt = select(func.count(Donation.id))
    if status:
        total_stmt = total_stmt.where(Donation.status == status)
    total = (await db.execute(total_stmt)).scalar() or 0

    stmt = stmt.order_by(Donation.donated_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).all()

    items = []
    for don, donor in rows:
        items.append({
            "id": don.id,
            "request_id": don.request_id,
            "donor_id": don.donor_id,
            "donor_name": donor.full_name,
            "donor_blood_group": donor.blood_group,
            "units_donated": don.units_donated,
            "status": don.status,
            "donated_at": don.donated_at.isoformat() if don.donated_at else None,
            "verified_at": don.verified_at.isoformat() if don.verified_at else None,
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@router.get("/donors/nearby")
async def admin_pure_nearby_donors(
    lat: float,
    lng: float,
    radius_km: float = 50.0,
    current_user: User = Depends(require_role(["ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Section 1.4: Pure location-based nearby search for operational visibility.
    Ranks non-deleted donors purely by Haversine distance.
    Deliberately skips blood-group compatibility and 90-day cooldown filters.
    """
    from app.services.matching import haversine_km

    stmt = select(Donor).where(Donor.is_deleted == False)
    donors = (await db.execute(stmt)).scalars().all()

    nearby = []
    for d in donors:
        dist = haversine_km(lat, lng, d.latitude, d.longitude)
        if dist <= radius_km:
            nearby.append({
                "id": d.id,
                "full_name": d.full_name,
                "blood_group": d.blood_group,
                "distance_km": round(dist, 2),
                "verification_status": d.verification_status,
                "is_available": d.is_available,
                "last_donation_date": d.last_donation_date.isoformat() if d.last_donation_date else None,
                "address": d.address
            })

    nearby.sort(key=lambda x: x["distance_km"])
    return nearby
