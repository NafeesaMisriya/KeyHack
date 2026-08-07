import hashlib
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from app.core.database import get_db
from app.models.user import User
from app.models.donor import Donor
from app.models.blood_request import BloodRequest
from app.models.broadcast_log import BroadcastLog
from app.schemas.request import (
    BloodRequestCreate, BloodRequestOut, BroadcastRequestPayload, RespondBroadcastPayload, BroadcastLogOut
)
from app.schemas.donor import MatchDonorOut
from app.api.auth import get_current_user, require_role
from app.services.matching import find_matching_donors, priority_score, is_donor_eligible_by_cooldown
from app.services.notifications import notification_provider
from app.services.geocoding import geocode_address_sync

router = APIRouter(prefix="/api/requests", tags=["Blood Requests"])

def generate_request_hash(requestor_id: str, patient_name: str, blood_group: str) -> str:
    raw = f"{requestor_id}:{patient_name.strip().lower()}:{blood_group.upper()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

@router.post("", response_model=BloodRequestOut)
async def create_blood_request(
    req_in: BloodRequestCreate,
    current_user: User = Depends(require_role(["REQUESTOR", "ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    now = datetime.now(timezone.utc)
    req_hash = generate_request_hash(current_user.id, req_in.patient_name, req_in.blood_group)

    five_min_ago = now - timedelta(minutes=5)
    stmt_hash = select(BloodRequest).where(
        and_(
            BloodRequest.request_hash == req_hash,
            BloodRequest.status.in_(["OPEN", "IN_PROGRESS"]),
            BloodRequest.created_at >= five_min_ago
        )
    )
    existing_recent = (await db.execute(stmt_hash)).scalar_one_or_none()
    if existing_recent:
        raise HTTPException(
            status_code=409,
            detail="Duplicate request detected. A matching open request was created within the last 5 minutes."
        )

    stmt_unique = select(BloodRequest).where(
        and_(
            BloodRequest.requestor_id == current_user.id,
            BloodRequest.patient_name == req_in.patient_name,
            BloodRequest.blood_group == req_in.blood_group,
            BloodRequest.status.in_(["OPEN", "IN_PROGRESS"])
        )
    )
    existing_open = (await db.execute(stmt_unique)).scalar_one_or_none()
    if existing_open:
        raise HTTPException(
            status_code=409,
            detail="An active blood request already exists for this patient and blood group."
        )

    expires_at = now + timedelta(hours=24)

    lat, lng = req_in.latitude, req_in.longitude
    if lat == 0.0 and lng == 0.0:
        coords = geocode_address_sync(req_in.hospital_name)
        if not coords:
            raise HTTPException(
                status_code=400,
                detail="Unable to resolve hospital location to geographic coordinates. Please use device location or enter a valid hospital address."
            )
        lat, lng = coords

    new_request = BloodRequest(
        requestor_id=current_user.id,
        patient_name=req_in.patient_name.strip(),
        blood_group=req_in.blood_group,
        units_needed=req_in.units_needed,
        units_fulfilled=0,
        hospital_name=req_in.hospital_name.strip(),
        latitude=lat,
        longitude=lng,
        urgency_level=req_in.urgency_level,
        status="OPEN",
        emergency_activated=(req_in.urgency_level == "CRITICAL_EMERGENCY"),
        request_hash=req_hash,
        blood_needed_by=req_in.blood_needed_by,
        created_at=now,
        expires_at=expires_at
    )
    db.add(new_request)
    await db.commit()
    await db.refresh(new_request)
    return BloodRequestOut.model_validate(new_request)

@router.get("", response_model=List[BloodRequestOut])
async def list_blood_requests(
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(BloodRequest)
    if current_user.role == "REQUESTOR":
        stmt = stmt.where(BloodRequest.requestor_id == current_user.id)
    if status_filter:
        stmt = stmt.where(BloodRequest.status == status_filter)
    stmt = stmt.order_by(BloodRequest.created_at.desc())
    result = await db.execute(stmt)
    requests = result.scalars().all()
    return [BloodRequestOut.model_validate(r) for r in requests]

@router.get("/{request_id}", response_model=BloodRequestOut)
async def get_blood_request_detail(
    request_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(BloodRequest).where(BloodRequest.id == request_id)
    req = (await db.execute(stmt)).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Blood request not found")
    return BloodRequestOut.model_validate(req)

@router.get("/{request_id}/matches", response_model=List[MatchDonorOut])
async def get_matching_donors_for_request(
    request_id: str,
    radius_km: float = 50.0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(BloodRequest).where(BloodRequest.id == request_id)
    req = (await db.execute(stmt)).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    matches = await find_matching_donors(db, req, max_radius_km=radius_km)
    output = []
    for donor, dist, score in matches:
        output.append(MatchDonorOut(
            donor_id=donor.id,
            full_name=donor.full_name,
            blood_group=donor.blood_group,
            distance_km=round(dist, 2),
            score=round(score, 2),
            last_donation_date=donor.last_donation_date,
            last_broadcast_at=donor.last_broadcast_at,
            total_donations=donor.total_donations
        ))
    return output

@router.get("/{request_id}/broadcasts", response_model=List[BroadcastLogOut])
async def get_request_broadcast_logs(
    request_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns all rows from broadcast_logs for the given blood request joined with donor details.
    Allows requestors to audit exactly which donors were notified and track their response states.
    """
    stmt_req = select(BloodRequest).where(BloodRequest.id == request_id)
    req = (await db.execute(stmt_req)).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    stmt = (
        select(BroadcastLog, Donor)
        .join(Donor, BroadcastLog.donor_id == Donor.id)
        .where(BroadcastLog.request_id == request_id)
        .order_by(BroadcastLog.sent_at.desc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    logs_out = []
    for log, donor in rows:
        logs_out.append(
            BroadcastLogOut(
                id=log.id,
                request_id=log.request_id,
                donor_id=log.donor_id,
                donor_name=donor.full_name,
                blood_group=donor.blood_group,
                distance_km=round(log.distance_km, 2),
                status=log.status,
                sent_at=log.sent_at,
                responded_at=log.responded_at,
                accepted_at=log.accepted_at,
                checkin_deadline=log.checkin_deadline
            )
        )
    return logs_out

@router.post("/{request_id}/broadcast")
async def trigger_broadcast_notifications(
    request_id: str,
    payload: BroadcastRequestPayload,
    current_user: User = Depends(require_role(["REQUESTOR", "ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(BloodRequest).where(BloodRequest.id == request_id)
    req = (await db.execute(stmt)).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Blood request not found")
    if req.status in ["FULFILLED", "CANCELLED", "EXPIRED"]:
        raise HTTPException(status_code=400, detail=f"Cannot broadcast for request in {req.status} status")

    remaining_units = req.units_needed - req.units_committed - req.units_fulfilled
    if remaining_units <= 0:
        return {"message": "All required units for this request are already committed or fulfilled.", "notified_count": 0}

    matches = await find_matching_donors(db, req, max_radius_km=payload.radius_km or 50.0)
    buffer_multiplier = 3
    target_broadcast_count = max(remaining_units, 0) * buffer_multiplier
    matches = matches[:target_broadcast_count]

    now = datetime.now(timezone.utc)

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

    await db.commit()

    if notified_count > 0:
        await notification_provider.send_broadcast_alert(
            notified_donor_user_ids,
            {
                "requestId": req.id,
                "bloodGroup": req.blood_group,
                "units": remaining_units,
                "hospital": req.hospital_name,
                "urgency": req.urgency_level,
                "location": {"lat": req.latitude, "lng": req.longitude}
            }
        )

    return {
        "message": f"Broadcast sent to {notified_count} eligible donors within {payload.radius_km}km radius",
        "notified_count": notified_count
    }

@router.post("/{request_id}/respond")
async def respond_to_broadcast(
    request_id: str,
    respond_in: RespondBroadcastPayload,
    current_user: User = Depends(require_role(["DONOR", "ADMIN"])),
    db: AsyncSession = Depends(get_db)
):
    stmt_donor = select(Donor).where(Donor.user_id == current_user.id)
    donor = (await db.execute(stmt_donor)).scalar_one_or_none()
    if not donor:
        raise HTTPException(status_code=404, detail="Donor profile not found")

    stmt_log = select(BroadcastLog).where(
        and_(BroadcastLog.request_id == request_id, BroadcastLog.donor_id == donor.id)
    )
    log = (await db.execute(stmt_log)).scalar_one_or_none()
    if not log:
        raise HTTPException(status_code=404, detail="Broadcast notification not found for this donor")

    now = datetime.now(timezone.utc)
    
    if respond_in.action == "SEEN":
        if log.status == "SENT":
            log.status = "SEEN"
        await db.commit()
    elif respond_in.action == "DECLINED":
        log.status = "DECLINED"
        log.responded_at = now
        await db.commit()
    elif respond_in.action == "ACCEPTED":
        # Section 4.2: Hard 90-day cooldown check & atomic slot reservation at ACCEPT time
        async with db.begin_nested() if db.in_transaction() else db.begin():
            is_eligible, next_eligible = is_donor_eligible_by_cooldown(donor, now)
            if not is_eligible:
                next_date_str = next_eligible.strftime("%Y-%m-%d") if next_eligible else "unknown"
                raise HTTPException(
                    status_code=400,
                    detail=f"Not yet eligible — next eligible date: {next_date_str}"
                )

            stmt_req = select(BloodRequest).where(BloodRequest.id == request_id).with_for_update()
            req = (await db.execute(stmt_req)).scalar_one_or_none()
            if not req:
                raise HTTPException(status_code=404, detail="Blood request not found")

            if req.units_committed + req.units_fulfilled >= req.units_needed:
                log.status = "SLOT_FILLED"
                log.responded_at = now
                await db.commit()
                return {"message": "All donor slots for this request have already been filled", "status": "SLOT_FILLED"}

            req.units_committed += 1
            if req.status == "OPEN":
                req.status = "IN_PROGRESS"

            log.status = "ACCEPTED_PENDING_DONATION"
            log.responded_at = now
            log.accepted_at = now
            log.checkin_deadline = now + timedelta(hours=2)

    stmt_req_fetch = select(BloodRequest).where(BloodRequest.id == request_id)
    req_obj = (await db.execute(stmt_req_fetch)).scalar_one_or_none()

    if req_obj:
        await notification_provider.send_donor_update(
            req_obj.requestor_id,
            {
                "requestId": req_obj.id,
                "donorId": donor.id,
                "donorName": donor.full_name,
                "status": log.status
            }
        )

    return {"message": f"Response '{log.status}' recorded successfully", "status": log.status}

@router.patch("/{request_id}/cancel", response_model=BloodRequestOut)
async def cancel_blood_request(
    request_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(BloodRequest).where(BloodRequest.id == request_id)
    req = (await db.execute(stmt)).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    if current_user.role != "ADMIN" and req.requestor_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to cancel this request")

    req.status = "CANCELLED"
    req.units_committed = 0

    # Mark active broadcast logs as EXPIRED / CANCELLED
    stmt_logs = select(BroadcastLog).where(
        and_(
            BroadcastLog.request_id == request_id,
            BroadcastLog.status.in_(["SENT", "SEEN", "ACCEPTED_PENDING_DONATION"])
        )
    )
    active_logs = (await db.execute(stmt_logs)).scalars().all()
    for b_log in active_logs:
        b_log.status = "EXPIRED"

    await db.commit()
    await db.refresh(req)
    return BloodRequestOut.model_validate(req)
