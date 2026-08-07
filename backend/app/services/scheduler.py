import logging
from datetime import datetime, timezone, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select, and_
from app.core.database import AsyncSessionLocal
from app.models.blood_request import BloodRequest
from app.services.notifications import notification_provider

from app.models.broadcast_log import BroadcastLog
from app.services.matching import priority_score, find_matching_donors

logger = logging.getLogger("scheduler")

scheduler = AsyncIOScheduler()

async def release_no_show_slots():
    """
    Section 1.4: APScheduler job running every ~5 minutes.
    Finds broadcast_logs where status='ACCEPTED_PENDING_DONATION' and checkin_deadline < now().
    Sets status to 'NO_SHOW', decrements units_committed, and re-triggers broadcast for remaining units.
    """
    logger.info("Running release_no_show_slots job...")
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        stmt = select(BroadcastLog).where(
            and_(
                BroadcastLog.status == "ACCEPTED_PENDING_DONATION",
                BroadcastLog.checkin_deadline != None,
                BroadcastLog.checkin_deadline < now
            )
        )
        logs = (await session.execute(stmt)).scalars().all()

        for log in logs:
            async with session.begin_nested() if session.in_transaction() else session.begin():
                req_stmt = select(BloodRequest).where(BloodRequest.id == log.request_id).with_for_update()
                req = (await session.execute(req_stmt)).scalar_one_or_none()
                if req:
                    log.status = "NO_SHOW"
                    if req.units_committed > 0:
                        req.units_committed -= 1
                    logger.warning(f"Donor {log.donor_id} marked NO_SHOW for request {req.id}. Slot released.")

                    # Re-trigger broadcast for remaining units
                    remaining = req.units_needed - req.units_committed - req.units_fulfilled
                    if remaining > 0 and req.status in ["OPEN", "IN_PROGRESS"]:
                        matches = await find_matching_donors(session, req, max_radius_km=50.0)
                        notified = 0
                        donor_uids = []
                        for donor, dist, _ in matches[:remaining * 3]:
                            stmt_check = select(BroadcastLog).where(
                                and_(BroadcastLog.request_id == req.id, BroadcastLog.donor_id == donor.id)
                            )
                            existing = (await session.execute(stmt_check)).scalar_one_or_none()
                            if not existing:
                                new_log = BroadcastLog(
                                    request_id=req.id, donor_id=donor.id,
                                    distance_km=dist, status="SENT", sent_at=now
                                )
                                session.add(new_log)
                                donor.last_broadcast_at = now
                                donor_uids.append(donor.user_id)
                                notified += 1
                        if notified > 0:
                            await notification_provider.send_broadcast_alert(
                                donor_uids,
                                {
                                    "requestId": req.id,
                                    "bloodGroup": req.blood_group,
                                    "units": remaining,
                                    "hospital": req.hospital_name,
                                    "urgency": req.urgency_level,
                                    "location": {"lat": req.latitude, "lng": req.longitude}
                                }
                            )
            await session.commit()

async def sweep_overstaying_requests():
    """
    Background job running every 60s to check open/in_progress blood requests
    that have passed escalation thresholds (20 min for emergency, 2 hours for normal),
    processed in priority_score DESC order (§2.4).
    """
    logger.info("Running overstaying requests sweep...")
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        emergency_threshold = now - timedelta(minutes=20)
        normal_threshold = now - timedelta(hours=2)

        stmt = select(BloodRequest).where(
            and_(
                BloodRequest.status.in_(["OPEN", "IN_PROGRESS"]),
                BloodRequest.emergency_activated == False
            )
        )
        result = await session.execute(stmt)
        requests = result.scalars().all()

        # Sort in priority_score DESC order (§2.4)
        requests.sort(key=lambda r: priority_score(r, now), reverse=True)

        for req in requests:
            created_at = req.created_at.replace(tzinfo=timezone.utc) if req.created_at.tzinfo is None else req.created_at
            
            should_escalate = False
            reason = ""

            if req.urgency_level == "CRITICAL_EMERGENCY" and created_at <= emergency_threshold:
                should_escalate = True
                reason = "Critical emergency unfulfilled past 20 minutes threshold"
            elif created_at <= normal_threshold:
                should_escalate = True
                reason = "Request unfulfilled past 2 hours threshold"
            elif req.blood_needed_by:
                bnb = req.blood_needed_by.replace(tzinfo=timezone.utc) if req.blood_needed_by.tzinfo is None else req.blood_needed_by
                if (bnb - now).total_seconds() <= 1800:
                    should_escalate = True
                    reason = "Medical deadline (blood_needed_by) within 30 minutes"

            if should_escalate:
                req.emergency_activated = True
                req.urgency_level = "CRITICAL_EMERGENCY"
                await session.commit()

                logger.warning(f"Escalated blood request {req.id}: {reason}")
                await notification_provider.send_escalation_alert({
                    "requestId": req.id,
                    "patientName": req.patient_name,
                    "bloodGroup": req.blood_group,
                    "reason": reason
                })

def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(sweep_overstaying_requests, "interval", seconds=60, id="overstay_sweep", replace_existing=True)
        scheduler.add_job(release_no_show_slots, "interval", minutes=5, id="no_show_release", replace_existing=True)
        scheduler.start()
        logger.info("APScheduler started.")

def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()
        logger.info("APScheduler stopped.")
