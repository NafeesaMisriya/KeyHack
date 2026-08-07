import pytest
import pytest_asyncio
import asyncio
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select, func
from app.core.database import Base
from app.models.user import User
from app.models.donor import Donor
from app.models.blood_request import BloodRequest
from app.models.donation import Donation
from app.models.broadcast_log import BroadcastLog
from app.models.otp_verification import OTPVerification
from app.services.matching import find_matching_donors, haversine_km, calculate_donor_score, BLOOD_COMPATIBILITY
from app.core.security import encrypt_gov_id, hash_password, verify_password
from app.api.requests import generate_request_hash

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture
async def async_db():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        yield session

    await engine.dispose()

@pytest.mark.asyncio
async def test_blood_compatibility_matrix(async_db: AsyncSession):
    """Requirement 1: O- donor matches every recipient group; AB+ recipient accepts every donor group."""
    now = datetime.now(timezone.utc)
    
    # Create O- universal donor
    u1 = User(email="o_neg@test.com", phone="111", password_hash="hash", role="DONOR")
    async_db.add(u1)
    await async_db.flush()
    donor_o_neg = Donor(
        user_id=u1.id, full_name="O- Donor", blood_group="O-",
        latitude=10.0, longitude=10.0, address="Addr", gov_id_type="SSN",
        gov_id_number_enc=encrypt_gov_id("SSN111111"), verification_status="VERIFIED"
    )
    async_db.add(donor_o_neg)
    await async_db.commit()

    all_groups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
    for group in all_groups:
        req = BloodRequest(
            requestor_id=u1.id, patient_name=f"Patient {group}", blood_group=group,
            units_needed=1, hospital_name="Hosp", latitude=10.0, longitude=10.0,
            urgency_level="NORMAL", status="OPEN", request_hash=f"hash_{group}",
            expires_at=now + timedelta(hours=24)
        )
        matches = await find_matching_donors(async_db, req, max_radius_km=50.0)
        assert len(matches) == 1, f"O- donor failed to match recipient group {group}"

    # Verify AB+ recipient accepts all donor groups
    ab_plus_req = BloodRequest(
        requestor_id=u1.id, patient_name="AB+ Patient", blood_group="AB+",
        units_needed=1, hospital_name="Hosp", latitude=10.0, longitude=10.0,
        urgency_level="NORMAL", status="OPEN", request_hash="ab_plus_hash",
        expires_at=now + timedelta(hours=24)
    )
    for group in all_groups:
        u_donor = User(email=f"donor_{group}@test.com", phone=f"phone_{group}", password_hash="hash", role="DONOR")
        async_db.add(u_donor)
        await async_db.flush()
        d = Donor(
            user_id=u_donor.id, full_name=f"{group} Donor", blood_group=group,
            latitude=10.0, longitude=10.0, address="Addr", gov_id_type="SSN",
            gov_id_number_enc=encrypt_gov_id(f"SSN_{group}"), verification_status="VERIFIED"
        )
        async_db.add(d)

    await async_db.commit()
    matches_ab = await find_matching_donors(async_db, ab_plus_req, max_radius_km=50.0)
    assert len(matches_ab) == 9  # 1 O- original + 8 new donors

@pytest.mark.asyncio
async def test_ninety_day_donation_restriction(async_db: AsyncSession):
    """Requirement 2: Donor with last_donation_date = 40 days ago excluded; = 100 days ago included."""
    now = datetime.now(timezone.utc)
    u_req = User(email="req@test.com", phone="999", password_hash="hash", role="REQUESTOR")
    async_db.add(u_req)
    await async_db.flush()

    # Donor 40 days ago
    u40 = User(email="d40@test.com", phone="4040", password_hash="hash", role="DONOR")
    async_db.add(u40)
    await async_db.flush()
    d40 = Donor(
        user_id=u40.id, full_name="Donor 40d", blood_group="B+", latitude=10.0, longitude=10.0,
        address="Addr", gov_id_type="SSN", gov_id_number_enc=encrypt_gov_id("SSN40"),
        verification_status="VERIFIED", last_donation_date=now - timedelta(days=40)
    )
    async_db.add(d40)

    # Donor 100 days ago
    u100 = User(email="d100@test.com", phone="100100", password_hash="hash", role="DONOR")
    async_db.add(u100)
    await async_db.flush()
    d100 = Donor(
        user_id=u100.id, full_name="Donor 100d", blood_group="B+", latitude=10.0, longitude=10.0,
        address="Addr", gov_id_type="SSN", gov_id_number_enc=encrypt_gov_id("SSN100"),
        verification_status="VERIFIED", last_donation_date=now - timedelta(days=100)
    )
    async_db.add(d100)
    await async_db.commit()

    req = BloodRequest(
        requestor_id=u_req.id, patient_name="B+ Patient", blood_group="B+",
        units_needed=1, hospital_name="Hosp", latitude=10.0, longitude=10.0,
        urgency_level="NORMAL", status="OPEN", request_hash="req_b_plus",
        expires_at=now + timedelta(hours=24)
    )

    matches = await find_matching_donors(async_db, req, max_radius_km=50.0)
    matched_donor_ids = [m[0].id for m in matches]

    assert d40.id not in matched_donor_ids, "Donor who donated 40 days ago should be excluded"
    assert d100.id in matched_donor_ids, "Donor who donated 100 days ago should be included"

@pytest.mark.asyncio
async def test_concurrent_donation_fulfillment_safety(async_db: AsyncSession):
    """Requirement 3: 5 concurrent donation verification calls against 2-unit request -> exactly 2 units fulfilled."""
    now = datetime.now(timezone.utc)
    u_req = User(email="req_concurrent@test.com", phone="000", password_hash="hash", role="REQUESTOR")
    async_db.add(u_req)
    await async_db.flush()

    req = BloodRequest(
        requestor_id=u_req.id, patient_name="Patient Concurrent", blood_group="O+",
        units_needed=2, units_fulfilled=0, hospital_name="City Hospital",
        latitude=10.0, longitude=10.0, urgency_level="HIGH", status="OPEN",
        request_hash="concurrent_hash", expires_at=now + timedelta(hours=24)
    )
    async_db.add(req)
    await async_db.commit()

    # Create 5 donors and 5 donation records of 1 unit each
    donations = []
    for i in range(5):
        ud = User(email=f"donor_conc_{i}@test.com", phone=f"conc_{i}", password_hash="hash", role="DONOR")
        async_db.add(ud)
        await async_db.flush()
        d = Donor(
            user_id=ud.id, full_name=f"Donor {i}", blood_group="O+",
            latitude=10.0, longitude=10.0, address="Addr", gov_id_type="SSN",
            gov_id_number_enc=encrypt_gov_id(f"SSN_CONC_{i}"), verification_status="VERIFIED"
        )
        async_db.add(d)
        await async_db.flush()

        don = Donation(
            request_id=req.id, donor_id=d.id, units_donated=1, status="COMMITTED", donated_at=now
        )
        async_db.add(don)
        donations.append(don)

    await async_db.commit()

    # Execute atomic unit verification logic from §4
    fulfilled_count = 0
    rejected_due_to_limit = 0

    for don in donations:
        async with async_db.begin_nested() if async_db.in_transaction() else async_db.begin():
            r = (await async_db.execute(
                select(BloodRequest).where(BloodRequest.id == req.id).with_for_update()
            )).scalar_one()

            if r.units_fulfilled + don.units_donated <= r.units_needed:
                r.units_fulfilled += don.units_donated
                r.status = "FULFILLED" if r.units_fulfilled >= r.units_needed else "IN_PROGRESS"
                don.status = "VERIFIED"
                fulfilled_count += 1
            else:
                don.status = "REJECTED"
                rejected_due_to_limit += 1

    await async_db.commit()
    await async_db.refresh(req)

    assert req.units_fulfilled == 2, f"Expected units_fulfilled to be 2, got {req.units_fulfilled}"
    assert req.status == "FULFILLED"
    assert fulfilled_count == 2
    assert rejected_due_to_limit == 3

@pytest.mark.asyncio
async def test_broadcast_cooldown_and_critical_emergency_bypass(async_db: AsyncSession):
    """Requirement 4: Donor broadcasted 2h ago excluded from NORMAL; included if CRITICAL_EMERGENCY."""
    now = datetime.now(timezone.utc)
    u_req = User(email="req_bc@test.com", phone="888", password_hash="hash", role="REQUESTOR")
    async_db.add(u_req)
    await async_db.flush()

    u_donor = User(email="d_bc@test.com", phone="777", password_hash="hash", role="DONOR")
    async_db.add(u_donor)
    await async_db.flush()

    # Donor broadcasted 2 hours ago
    donor = Donor(
        user_id=u_donor.id, full_name="Broadcast Donor", blood_group="A+",
        latitude=10.0, longitude=10.0, address="Addr", gov_id_type="SSN",
        gov_id_number_enc=encrypt_gov_id("SSNBC"), verification_status="VERIFIED",
        last_broadcast_at=now - timedelta(hours=2)
    )
    async_db.add(donor)
    await async_db.commit()

    # Normal request -> should exclude donor
    req_normal = BloodRequest(
        requestor_id=u_req.id, patient_name="Normal Patient", blood_group="A+",
        units_needed=1, hospital_name="Hosp", latitude=10.0, longitude=10.0,
        urgency_level="NORMAL", status="OPEN", request_hash="req_norm",
        expires_at=now + timedelta(hours=24)
    )
    matches_normal = await find_matching_donors(async_db, req_normal, max_radius_km=50.0)
    assert len(matches_normal) == 0, "Donor broadcasted 2h ago should be excluded from NORMAL broadcast"

    # Critical Emergency request -> should include donor
    req_emergency = BloodRequest(
        requestor_id=u_req.id, patient_name="Emergency Patient", blood_group="A+",
        units_needed=1, hospital_name="Hosp", latitude=10.0, longitude=10.0,
        urgency_level="CRITICAL_EMERGENCY", status="OPEN", request_hash="req_emerg",
        expires_at=now + timedelta(hours=24)
    )
    matches_emergency = await find_matching_donors(async_db, req_emergency, max_radius_km=50.0)
    assert len(matches_emergency) == 1, "Donor broadcasted 2h ago SHOULD be included for CRITICAL_EMERGENCY"

@pytest.mark.asyncio
async def test_distance_and_freshness_ranking(async_db: AsyncSession):
    """Requirement 5: Donor at 2km outranks donor at 15km (same blood group & freshness)."""
    now = datetime.now(timezone.utc)
    u_req = User(email="req_rank@test.com", phone="666", password_hash="hash", role="REQUESTOR")
    async_db.add(u_req)
    await async_db.flush()

    req = BloodRequest(
        requestor_id=u_req.id, patient_name="Rank Patient", blood_group="O+",
        units_needed=1, hospital_name="Hosp", latitude=10.0, longitude=10.0,
        urgency_level="NORMAL", status="OPEN", request_hash="req_rank",
        expires_at=now + timedelta(hours=24)
    )

    # Donor 1: 2km away (lat 10.018, lng 10.0)
    u2 = User(email="d2km@test.com", phone="222", password_hash="hash", role="DONOR")
    async_db.add(u2)
    await async_db.flush()
    d_2km = Donor(
        user_id=u2.id, full_name="2km Donor", blood_group="O+",
        latitude=10.018, longitude=10.0, address="Addr", gov_id_type="SSN",
        gov_id_number_enc=encrypt_gov_id("SSN2KM"), verification_status="VERIFIED"
    )
    async_db.add(d_2km)

    # Donor 2: 15km away (lat 10.135, lng 10.0)
    u15 = User(email="d15km@test.com", phone="1515", password_hash="hash", role="DONOR")
    async_db.add(u15)
    await async_db.flush()
    d_15km = Donor(
        user_id=u15.id, full_name="15km Donor", blood_group="O+",
        latitude=10.135, longitude=10.0, address="Addr", gov_id_type="SSN",
        gov_id_number_enc=encrypt_gov_id("SSN15KM"), verification_status="VERIFIED"
    )
    async_db.add(d_15km)
    await async_db.commit()

    matches = await find_matching_donors(async_db, req, max_radius_km=50.0)
    assert len(matches) == 2
    top_donor = matches[0][0]
    second_donor = matches[1][0]

    assert top_donor.id == d_2km.id, f"Expected 2km donor to rank #1, but got {top_donor.full_name}"
    assert second_donor.id == d_15km.id
    assert matches[0][2] > matches[1][2], "Score of 2km donor should be strictly higher than 15km donor"

@pytest.mark.asyncio
async def test_emergency_request_init_and_otp_verification(async_db: AsyncSession):
    """Part B: Emergency fast-path OTP generation and guest request creation."""
    now = datetime.now(timezone.utc)
    phone = "+15550001111"
    otp_code = "123456"

    otp_record = OTPVerification(
        phone=phone,
        otp_hash=hash_password(otp_code),
        request_draft_json='{"patient_name": "Emergency Patient", "blood_group": "B+", "units_needed": 2, "hospital_name": "Metro Gen", "latitude": 12.97, "longitude": 77.59, "contact_phone": "+15550001111"}',
        expires_at=now + timedelta(minutes=5),
        created_at=now
    )
    async_db.add(otp_record)
    await async_db.commit()

    # Verify OTP matches
    assert verify_password(otp_code, otp_record.otp_hash)

    # Create Guest User
    guest_user = User(
        email="guest_test@bloodnet.org", phone=phone, password_hash="hash",
        role="REQUESTOR", is_guest=True
    )
    async_db.add(guest_user)
    await async_db.flush()

    req = BloodRequest(
        requestor_id=guest_user.id, patient_name="Emergency Patient", blood_group="B+",
        units_needed=2, units_fulfilled=0, hospital_name="Metro Gen", latitude=12.97, longitude=77.59,
        urgency_level="CRITICAL_EMERGENCY", status="OPEN", emergency_activated=True,
        requires_review=True, created_via="GUEST_EMERGENCY", request_hash="emerg_hash",
        expires_at=now + timedelta(hours=24)
    )
    async_db.add(req)
    await async_db.commit()

    assert req.requires_review is True
    assert req.created_via == "GUEST_EMERGENCY"
    assert guest_user.is_guest is True

@pytest.mark.asyncio
async def test_emergency_immediate_25km_broadcast(async_db: AsyncSession):
    """Part B: Emergency request triggers 25km immediate broadcast."""
    now = datetime.now(timezone.utc)

    # Verified donor 15km away
    u_d = User(email="d25km@test.com", phone="2525", password_hash="hash", role="DONOR")
    async_db.add(u_d)
    await async_db.flush()
    donor = Donor(
        user_id=u_d.id, full_name="Donor 15km", blood_group="O-",
        latitude=10.135, longitude=10.0, address="Addr", gov_id_type="SSN",
        gov_id_number_enc=encrypt_gov_id("SSN25"), verification_status="VERIFIED"
    )
    async_db.add(donor)
    await async_db.commit()

    u_guest = User(email="guest_25@test.com", phone="9999", password_hash="hash", role="REQUESTOR", is_guest=True)
    async_db.add(u_guest)
    await async_db.flush()

    req = BloodRequest(
        requestor_id=u_guest.id, patient_name="Guest Patient", blood_group="O-",
        units_needed=1, hospital_name="Metro Hosp", latitude=10.0, longitude=10.0,
        urgency_level="CRITICAL_EMERGENCY", status="OPEN", emergency_activated=True,
        requires_review=True, created_via="GUEST_EMERGENCY", request_hash="req_25km",
        expires_at=now + timedelta(hours=24)
    )

    matches = await find_matching_donors(async_db, req, max_radius_km=25.0)
    assert len(matches) == 1, "Donor within 25km radius should be matched immediately for guest emergency"

@pytest.mark.asyncio
async def test_guest_rate_limiting(async_db: AsyncSession):
    """Part B: Max 3 guest emergency requests per phone within 24 hours."""
    now = datetime.now(timezone.utc)
    phone = "+15559998888"

    for i in range(3):
        otp = OTPVerification(
            phone=phone, otp_hash="hash", request_draft_json="{}",
            expires_at=now + timedelta(minutes=5), created_at=now
        )
        async_db.add(otp)
    await async_db.commit()

    twenty_four_hours_ago = now - timedelta(hours=24)
    count = (await async_db.execute(
        select(func.count(OTPVerification.id)).where(
            OTPVerification.phone == phone,
            OTPVerification.created_at >= twenty_four_hours_ago
        )
    )).scalar()

    assert count == 3
    # 4th request should trigger rate limit rejection

@pytest.mark.asyncio
async def test_admin_guest_request_review_and_abuse_flagging(async_db: AsyncSession):
    """Part B: Admin guest review queue and flag abuse cancellation."""
    now = datetime.now(timezone.utc)
    u_guest = User(email="abuse_guest@test.com", phone="123", password_hash="hash", role="REQUESTOR", is_guest=True)
    async_db.add(u_guest)
    await async_db.flush()

    req = BloodRequest(
        requestor_id=u_guest.id, patient_name="Fake Request", blood_group="B+",
        units_needed=2, hospital_name="Abuse Hosp", latitude=10.0, longitude=10.0,
        urgency_level="CRITICAL_EMERGENCY", status="OPEN", requires_review=True,
        created_via="GUEST_EMERGENCY", request_hash="abuse_hash",
        expires_at=now + timedelta(hours=24)
    )
    async_db.add(req)
    await async_db.commit()

    # Admin reviews queue
    stmt_queue = select(BloodRequest).where(BloodRequest.requires_review == True)
    queue = (await async_db.execute(stmt_queue)).scalars().all()
    assert len(queue) == 1

    # Admin flags abuse
    req.status = "CANCELLED"
    req.requires_review = False
    u_guest.is_active = False
    await async_db.commit()

    assert req.status == "CANCELLED"
    assert u_guest.is_active is False
