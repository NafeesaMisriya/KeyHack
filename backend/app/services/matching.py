import math
from datetime import datetime, timezone, timedelta
from typing import List, Tuple, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from app.models.donor import Donor
from app.models.blood_request import BloodRequest

BLOOD_COMPATIBILITY = {
    "A+": ["A+", "A-", "O+", "O-"],
    "A-": ["A-", "O-"],
    "B+": ["B+", "B-", "O+", "O-"],
    "B-": ["B-", "O-"],
    "AB+": ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"],  # universal recipient accepts all
    "AB-": ["A-", "B-", "AB-", "O-"],
    "O+": ["O+", "O-"],
    "O-": ["O-"],  # universal donor
}

def is_donor_eligible_by_cooldown(donor: Donor, now_utc: Optional[datetime] = None) -> Tuple[bool, Optional[datetime]]:
    """
    Section 4.1: Shared single source of truth helper for 90-day donation cooldown.
    Returns (is_eligible, next_eligible_date).
    """
    if now_utc is None:
        now_utc = datetime.now(timezone.utc)
    elif now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)

    if not donor.last_donation_date:
        return True, None

    ld = donor.last_donation_date
    if ld.tzinfo is None:
        ld = ld.replace(tzinfo=timezone.utc)

    next_eligible = ld + timedelta(days=90)
    is_eligible = now_utc >= next_eligible
    return is_eligible, next_eligible

def priority_score(blood_request: BloodRequest, now_utc: Optional[datetime] = None) -> float:
    """
    Section 3.3: Dynamic request priority scoring.
    Urgency Base + Aging Bonus + Blood Needed-By Proximity Bonus.
    """
    if now_utc is None:
        now_utc = datetime.now(timezone.utc)
    
    urgency = blood_request.urgency_level
    if urgency == "CRITICAL_EMERGENCY":
        base = 100.0
    elif urgency == "HIGH":
        base = 50.0
    else:
        base = 10.0

    created_at = blood_request.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    aging_minutes = max(0.0, (now_utc - created_at).total_seconds() / 60.0)
    aging_bonus = min(aging_minutes * 0.5, 30.0)  # cap aging bonus at 30

    needed_bonus = 0.0
    if blood_request.blood_needed_by:
        bnb = blood_request.blood_needed_by
        if bnb.tzinfo is None:
            bnb = bnb.replace(tzinfo=timezone.utc)
        mins_remaining = (bnb - now_utc).total_seconds() / 60.0
        if mins_remaining <= 120:
            # Scale bonus from +30 (if due now or overdue) down to +0 (if 2 hours out)
            needed_bonus = max(0.0, 30.0 * (1.0 - max(0.0, mins_remaining) / 120.0))

    return base + aging_bonus + needed_bonus

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0  # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2.0)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0)**2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c

def calculate_donor_score(distance_km: float, last_donation_date: datetime, last_broadcast_at: datetime, now_utc: datetime) -> float:
    score = 100.0 / (1.0 + distance_km)

    # Freshness bonus (+20 if never donated or last donation > 180 days)
    if last_donation_date is None:
        score += 20.0
    else:
        ld = last_donation_date.replace(tzinfo=timezone.utc) if last_donation_date.tzinfo is None else last_donation_date
        if (now_utc - ld).days > 180:
            score += 20.0

    # Fatigue penalty (-30 if broadcasted within 48h)
    if last_broadcast_at is not None:
        lb = last_broadcast_at.replace(tzinfo=timezone.utc) if last_broadcast_at.tzinfo is None else last_broadcast_at
        if (now_utc - lb).total_seconds() <= 48 * 3600:
            score -= 30.0

    return score

async def find_matching_donors(
    session: AsyncSession,
    blood_request: BloodRequest,
    max_radius_km: float = 50.0
) -> List[Tuple[Donor, float, float]]:
    """
    Finds and ranks compatible donors for a given blood request according to §5 spec.
    Returns list of tuples: (Donor, distance_km, score)
    """
    now = datetime.now(timezone.utc)
    twentyfour_hours_ago = now - timedelta(hours=24)

    compatible_groups = BLOOD_COMPATIBILITY.get(blood_request.blood_group, [blood_request.blood_group])

    # Lat/Lng bounding box pre-filter (+/- 0.5 degrees ~ 50-55km)
    lat_min = blood_request.latitude - 0.5
    lat_max = blood_request.latitude + 0.5
    lng_min = blood_request.longitude - 0.5
    lng_max = blood_request.longitude + 0.5

    conditions = [
        Donor.blood_group.in_(compatible_groups),
        Donor.verification_status == "VERIFIED",
        Donor.is_available == True,
        Donor.is_deleted == False,
        Donor.latitude.between(lat_min, lat_max),
        Donor.longitude.between(lng_min, lng_max)
    ]

    # Broadcast Cooldown check: bypass if CRITICAL_EMERGENCY
    if blood_request.urgency_level != "CRITICAL_EMERGENCY":
        conditions.append(
            or_(Donor.last_broadcast_at == None, Donor.last_broadcast_at <= twentyfour_hours_ago)
        )

    stmt = select(Donor).where(and_(*conditions))
    result = await session.execute(stmt)
    candidate_donors = result.scalars().all()

    ranked_results = []
    for donor in candidate_donors:
        # Enforce 90-day cooldown via shared helper (§4.1)
        eligible, _ = is_donor_eligible_by_cooldown(donor, now)
        if not eligible:
            continue

        dist = haversine_km(blood_request.latitude, blood_request.longitude, donor.latitude, donor.longitude)
        if dist <= max_radius_km:
            score = calculate_donor_score(dist, donor.last_donation_date, donor.last_broadcast_at, now)
            ranked_results.append((donor, dist, score))

    # Sort by score descending (highest score first)
    ranked_results.sort(key=lambda x: x[2], reverse=True)
    return ranked_results
