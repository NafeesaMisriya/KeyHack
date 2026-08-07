from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.user import User
from app.models.donor import Donor
from app.models.blood_request import BloodRequest
from app.models.donation import Donation
from app.schemas.donation import DonationCheckin, DonationVerify, DonationOut
from app.api.auth import get_current_user, require_role
from app.services.matching import is_donor_eligible_by_cooldown
from app.services.notifications import notification_provider

router = APIRouter(prefix="/api/donations", tags=["Donations"])

@router.post("/checkin", response_model=DonationOut)
async def checkin_donation(
    checkin_in: DonationCheckin,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify donor exists
    stmt_donor = select(Donor).where(Donor.id == checkin_in.donor_id, Donor.is_deleted == False)
    donor = (await db.execute(stmt_donor)).scalar_one_or_none()
    if not donor:
        raise HTTPException(status_code=404, detail="Donor profile not found")

    if checkin_in.request_id:
        stmt_req = select(BloodRequest).where(BloodRequest.id == checkin_in.request_id)
        req = (await db.execute(stmt_req)).scalar_one_or_none()
        if not req:
            raise HTTPException(status_code=404, detail="Blood request not found")

    now = datetime.now(timezone.utc)
    new_donation = Donation(
        request_id=checkin_in.request_id,
        donor_id=checkin_in.donor_id,
        units_donated=checkin_in.units_donated,
        status="COMMITTED",
        donated_at=now
    )
    db.add(new_donation)
    await db.commit()
    await db.refresh(new_donation)
    return DonationOut.model_validate(new_donation)

@router.post("/{donation_id}/verify", response_model=DonationOut)
async def verify_donation(
    donation_id: str,
    verify_in: DonationVerify,
    current_user: User = Depends(require_role(["ADMIN", "REQUESTOR"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Executes the exact §4 atomic transaction for unit fulfillment verification.
    Guarantees no race condition or over-fulfillment.
    """
    # Fetch donation record
    stmt_don = select(Donation).where(Donation.id == donation_id)
    donation = (await db.execute(stmt_don)).scalar_one_or_none()
    if not donation:
        raise HTTPException(status_code=404, detail="Donation record not found")

    if donation.status in ["VERIFIED", "REJECTED"]:
        raise HTTPException(status_code=400, detail=f"Donation already in '{donation.status}' state")

    now = datetime.now(timezone.utc)

    if verify_in.action == "REJECT":
        donation.status = "REJECTED"
        donation.verified_at = now
        donation.verified_by_user_id = current_user.id
        await db.commit()
        await db.refresh(donation)
        return DonationOut.model_validate(donation)

    # EXACT TRANSACTION FROM §4 FOR VERIFICATION & FULFILLMENT
    request_id = donation.request_id
    donor_id = donation.donor_id
    units_donated = donation.units_donated

    # Section 4.3: Hard safety net check for 90-day cooldown
    stmt_donor = select(Donor).where(Donor.id == donor_id)
    donor_obj = (await db.execute(stmt_donor)).scalar_one_or_none()
    if donor_obj:
        is_eligible, next_eligible = is_donor_eligible_by_cooldown(donor_obj, now)
        if not is_eligible:
            next_date_str = next_eligible.strftime("%Y-%m-%d") if next_eligible else "unknown"
            raise HTTPException(
                status_code=400,
                detail=f"Verification failed: Donor is currently in 90-day cooldown until {next_date_str}"
            )

    if request_id:
        # Atomic lock transaction (§1.3 & §4)
        async with db.begin_nested() if db.in_transaction() else db.begin():
            req_stmt = (
                select(BloodRequest)
                .where(BloodRequest.id == request_id)
                .with_for_update()  # Row lock for thread safety
            )
            req_result = await db.execute(req_stmt)
            request_obj = req_result.scalar_one_or_none()
            if not request_obj:
                raise HTTPException(status_code=404, detail="Blood request not found")

            if request_obj.units_fulfilled + units_donated > request_obj.units_needed:
                raise HTTPException(
                    status_code=409,
                    detail=f"Verification failed: Would exceed units needed ({request_obj.units_fulfilled + units_donated} > {request_obj.units_needed})"
                )

            # Move slot from committed -> fulfilled
            if request_obj.units_committed > 0:
                request_obj.units_committed -= 1
            request_obj.units_fulfilled += units_donated
            request_obj.status = (
                "FULFILLED" if request_obj.units_fulfilled >= request_obj.units_needed else "IN_PROGRESS"
            )

            # Update broadcast log to COMPLETED
            from app.models.broadcast_log import BroadcastLog
            stmt_bclog = select(BroadcastLog).where(
                BroadcastLog.request_id == request_id,
                BroadcastLog.donor_id == donor_id
            )
            bc_log = (await db.execute(stmt_bclog)).scalar_one_or_none()
            if bc_log:
                bc_log.status = "COMPLETED"

    # Update donation status
    donation.status = "VERIFIED"
    donation.verified_at = now
    donation.verified_by_user_id = current_user.id

    # Update donor last_donation_date and total_donations
    stmt_donor = select(Donor).where(Donor.id == donor_id)
    donor_obj = (await db.execute(stmt_donor)).scalar_one_or_none()
    if donor_obj:
        donor_obj.last_donation_date = now
        donor_obj.total_donations += units_donated

    await db.commit()

    # Emit real-time fulfillment progress if tied to request
    if request_id:
        req_refreshed = (await db.execute(select(BloodRequest).where(BloodRequest.id == request_id))).scalar_one()
        await notification_provider.send_fulfillment_update({
            "requestId": request_id,
            "unitsFulfilled": req_refreshed.units_fulfilled,
            "unitsNeeded": req_refreshed.units_needed,
            "status": req_refreshed.status
        })

    return DonationOut.model_validate(donation)

@router.get("", response_model=List[DonationOut])
async def list_donations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Donation).order_by(Donation.donated_at.desc())
    if current_user.role == "DONOR":
        stmt_donor = select(Donor).where(Donor.user_id == current_user.id)
        donor = (await db.execute(stmt_donor)).scalar_one_or_none()
        if donor:
            stmt = stmt.where(Donation.donor_id == donor.id)
        else:
            return []
    result = await db.execute(stmt)
    donations = result.scalars().all()
    return [DonationOut.model_validate(d) for d in donations]
