import asyncio
from datetime import datetime, timezone, timedelta
from app.core.database import AsyncSessionLocal, engine, Base
from app.models.user import User
from app.models.donor import Donor
from app.models.blood_request import BloodRequest
from app.models.broadcast_log import BroadcastLog
from app.models.donation import Donation
from app.core.security import hash_password, encrypt_gov_id
from app.api.requests import generate_request_hash

async def seed_database():
    print("Resetting database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        print("Seeding comprehensive dataset & edge cases (Section 2)...")
        now = datetime.now(timezone.utc)

        # -------------------------------------------------------------
        # 1. ADMIN USER
        # -------------------------------------------------------------
        admin = User(
            email="admin@bloodnet.org",
            phone="+10000000000",
            password_hash=hash_password("adminpassword123"),
            role="ADMIN"
        )
        session.add(admin)

        # -------------------------------------------------------------
        # 2. REQUESTOR USERS
        # -------------------------------------------------------------
        requestor1 = User(
            email="requestor@bloodnet.org",
            phone="+10000000001",
            password_hash=hash_password("requestorpassword123"),
            role="REQUESTOR"
        )
        session.add(requestor1)

        requestor2 = User(
            email="stjude@bloodnet.org",
            phone="+10000000099",
            password_hash=hash_password("requestorpassword123"),
            role="REQUESTOR"
        )
        session.add(requestor2)

        # Guest Emergency Requestor User
        guest_user = User(
            email="guest_emerg_1@bloodnet.org",
            phone="+15550009999",
            password_hash=hash_password("guestpass123"),
            role="REQUESTOR",
            is_guest=True
        )
        session.add(guest_user)

        await session.flush()

        # -------------------------------------------------------------
        # 3. DONORS (COVERING ALL 8 BLOOD GROUPS & COOLDOWN BOUNDARIES)
        # -------------------------------------------------------------

        # Donor 1: B+ Verified, Available, 1.1km away, Never Donated -> HIGH RANK MATCH
        u1 = User(email="donor1@bloodnet.org", phone="+10000000002", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u1); await session.flush()
        d1 = Donor(
            user_id=u1.id, full_name="John Doe (B+ Verified & Available)", blood_group="B+",
            latitude=12.9800, longitude=77.6000, address="123 Central Park Ave, Metro City",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("AB12345678"),
            verification_status="VERIFIED", is_available=True, weight_kg=72.0, last_donation_date=None
        )
        session.add(d1)

        # Donor 2: O- Universal Donor, Verified, Available, 10.5km away, Donated 100 days ago -> ELIGIBLE FOR ALL
        u2 = User(email="donor2@bloodnet.org", phone="+10000000003", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u2); await session.flush()
        d2 = Donor(
            user_id=u2.id, full_name="Jane Smith (O- Universal Donor)", blood_group="O-",
            latitude=13.0500, longitude=77.6500, address="456 Sunset Blvd, Metro City",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS98765432"),
            verification_status="VERIFIED", is_available=True, weight_kg=61.0,
            last_donation_date=now - timedelta(days=100)
        )
        session.add(d2)

        # Donor 3: A+ Verified, Available, Donated 40 days ago -> EDGE CASE: 90-DAY COOLDOWN (EXCLUDED)
        u3 = User(email="donor3@bloodnet.org", phone="+10000000004", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u3); await session.flush()
        d3 = Donor(
            user_id=u3.id, full_name="Robert Johnson (40d Cooldown Excluded)", blood_group="A+",
            latitude=12.9600, longitude=77.5800, address="789 Pine Street, Metro City",
            gov_id_type="Driver License", gov_id_number_enc=encrypt_gov_id("DL55544433"),
            verification_status="VERIFIED", is_available=True, weight_kg=80.0,
            last_donation_date=now - timedelta(days=40)
        )
        session.add(d3)

        # Donor 4: AB+ Pending Approval -> EDGE CASE: UNVERIFIED / PENDING ADMIN REVIEW
        u4 = User(email="donor4@bloodnet.org", phone="+10000000005", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u4); await session.flush()
        d4 = Donor(
            user_id=u4.id, full_name="Alice Williams (Pending Admin Approval)", blood_group="AB+",
            latitude=12.9750, longitude=77.5900, address="101 Maple Drive, Metro City",
            gov_id_type="Aadhaar", gov_id_number_enc=encrypt_gov_id("AADHAAR1234567"),
            verification_status="PENDING", is_available=True, weight_kg=58.0
        )
        session.add(d4)

        # Donor 5: B+ Verified, UNAVAILABLE -> EDGE CASE: TOGGLED OFF AVAILABILITY (EXCLUDED)
        u5 = User(email="donor5@bloodnet.org", phone="+10000000006", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u5); await session.flush()
        d5 = Donor(
            user_id=u5.id, full_name="David Miller (Marked Unavailable)", blood_group="B+",
            latitude=12.9720, longitude=77.5950, address="55 Hospital Road, Metro City",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("SSN88877766"),
            verification_status="VERIFIED", is_available=False, weight_kg=75.0
        )
        session.add(d5)

        # Donor 6: O+ Verified, Available, Broadcasted 2h ago -> EDGE CASE: 24h BROADCAST COOLDOWN
        u6 = User(email="donor6@bloodnet.org", phone="+10000000007", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u6); await session.flush()
        d6 = Donor(
            user_id=u6.id, full_name="Emily Davis (Broadcasted 2h Ago)", blood_group="O+",
            latitude=12.9780, longitude=77.5920, address="33 Oak Lane, Metro City",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS11223344"),
            verification_status="VERIFIED", is_available=True, weight_kg=64.0,
            last_broadcast_at=now - timedelta(hours=2)
        )
        session.add(d6)

        # Donor 7: AB- Verified, Available, 45km away -> EDGE CASE: FAR DISTANCE BOUNDARY
        u7 = User(email="donor7@bloodnet.org", phone="+10000000008", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u7); await session.flush()
        d7 = Donor(
            user_id=u7.id, full_name="Michael Brown (45km Distance Boundary)", blood_group="AB-",
            latitude=13.3500, longitude=77.8500, address="Outer Bypass Road, North Suburb",
            gov_id_type="Driver License", gov_id_number_enc=encrypt_gov_id("DL99900011"),
            verification_status="VERIFIED", is_available=True, weight_kg=85.0
        )
        session.add(d7)

        # Donor 8: A- Rejected Verification Status -> EDGE CASE: REJECTED GOV ID
        u8 = User(email="donor8@bloodnet.org", phone="+10000000009", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u8); await session.flush()
        d8 = Donor(
            user_id=u8.id, full_name="Sophia Wilson (Rejected Gov ID)", blood_group="A-",
            latitude=12.9700, longitude=77.6000, address="12 River Road, Metro City",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("INVALID1234"),
            verification_status="REJECTED", rejection_reason="Blurry document photo",
            is_available=True, weight_kg=60.0
        )
        session.add(d8)

        # Donor 9: B- BOUNDARY CASE 85 DAYS AGO -> EXCLUDED BY 90-DAY COOLDOWN
        u9 = User(email="donor9@bloodnet.org", phone="+10000000010", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u9); await session.flush()
        d9 = Donor(
            user_id=u9.id, full_name="Marcus Vance (85d Cooldown Boundary Excluded)", blood_group="B-",
            latitude=12.9730, longitude=77.5930, address="14 Broadway, Metro City",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS85858585"),
            verification_status="VERIFIED", is_available=True, weight_kg=78.0,
            last_donation_date=now - timedelta(days=85)
        )
        session.add(d9)

        # Donor 10: B- BOUNDARY CASE 91 DAYS AGO -> ELIGIBLE BY 90-DAY COOLDOWN
        u10 = User(email="donor10@bloodnet.org", phone="+10000000011", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u10); await session.flush()
        d10 = Donor(
            user_id=u10.id, full_name="Victor Stone (91d Cooldown Boundary Eligible)", blood_group="B-",
            latitude=12.9740, longitude=77.5940, address="88 Hillside Terrace, Metro City",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("ID91919191"),
            verification_status="VERIFIED", is_available=True, weight_kg=70.0,
            last_donation_date=now - timedelta(days=91)
        )
        session.add(d10)

        await session.flush()

        # -------------------------------------------------------------
        # 4. BLOOD REQUESTS (COVERING URGENCY, MULTI-UNIT, NEEDED-BY DATES)
        # -------------------------------------------------------------

        # Request 1: Normal B+ Request, 2 Units Needed, OPEN, Needed By 45 mins out
        req1_hash = generate_request_hash(requestor1.id, "Sarah Connor", "B+")
        req1 = BloodRequest(
            requestor_id=requestor1.id, patient_name="Sarah Connor", blood_group="B+",
            units_needed=2, units_committed=0, units_fulfilled=0, hospital_name="Metro City General Hospital",
            latitude=12.9716, longitude=77.5946, urgency_level="NORMAL", status="OPEN",
            emergency_activated=False, request_hash=req1_hash,
            blood_needed_by=now + timedelta(minutes=45),  # 45 mins out (proximity bonus)
            created_at=now, expires_at=now + timedelta(hours=24)
        )
        session.add(req1)

        # Request 2: CRITICAL_EMERGENCY Request (Bypasses 24h broadcast cooldown)
        req2_hash = generate_request_hash(requestor1.id, "Arthur Pendelton", "A+")
        req2 = BloodRequest(
            requestor_id=requestor1.id, patient_name="Arthur Pendelton", blood_group="A+",
            units_needed=1, units_committed=0, units_fulfilled=0, hospital_name="Emergency Trauma Care Center",
            latitude=12.9750, longitude=77.5900, urgency_level="CRITICAL_EMERGENCY", status="OPEN",
            emergency_activated=True, request_hash=req2_hash,
            blood_needed_by=now + timedelta(hours=1),
            created_at=now, expires_at=now + timedelta(hours=12)
        )
        session.add(req2)

        # Request 3: Multi-Unit Request (3 Units: 1 Fulfilled, 1 Committed, 1 Open)
        req3_hash = generate_request_hash(requestor1.id, "Elena Rostova", "AB+")
        req3 = BloodRequest(
            requestor_id=requestor1.id, patient_name="Elena Rostova", blood_group="AB+",
            units_needed=3, units_committed=1, units_fulfilled=1, hospital_name="Metro City General Hospital",
            latitude=12.9716, longitude=77.5946, urgency_level="HIGH", status="IN_PROGRESS",
            emergency_activated=False, request_hash=req3_hash,
            blood_needed_by=now + timedelta(days=2),
            created_at=now - timedelta(hours=1), expires_at=now + timedelta(hours=23)
        )
        session.add(req3)

        # Request 4: FULFILLED Request (1/1 fulfilled)
        req4_hash = generate_request_hash(requestor2.id, "Baby Maya", "O-")
        req4 = BloodRequest(
            requestor_id=requestor2.id, patient_name="Baby Maya", blood_group="O-",
            units_needed=1, units_committed=0, units_fulfilled=1, hospital_name="St. Jude Children's Hospital",
            latitude=13.0500, longitude=77.6500, urgency_level="NORMAL", status="FULFILLED",
            emergency_activated=False, request_hash=req4_hash,
            blood_needed_by=None,
            created_at=now - timedelta(hours=5), expires_at=now + timedelta(hours=19)
        )
        session.add(req4)

        # Request 5: Guest Emergency Fast-Path Request
        req5_hash = generate_request_hash(guest_user.id, "Guest Emergency Patient", "B+")
        req5 = BloodRequest(
            requestor_id=guest_user.id, patient_name="Guest Emergency Patient", blood_group="B+",
            units_needed=2, units_committed=0, units_fulfilled=0, hospital_name="Downtown Trauma Center",
            latitude=12.9716, longitude=77.5946, urgency_level="CRITICAL_EMERGENCY", status="OPEN",
            emergency_activated=True, requires_review=True, created_via="GUEST_EMERGENCY",
            request_hash=req5_hash, blood_needed_by=now + timedelta(minutes=30),
            created_at=now, expires_at=now + timedelta(hours=12)
        )
        session.add(req5)

        await session.flush()

        # -------------------------------------------------------------
        # 5. BROADCAST LOGS (REAL LINKED RECORDS SPANNING MULTIPLE STATUSES)
        # -------------------------------------------------------------
        
        # Logs for Request 1 (Sarah Connor - B+)
        b_log1 = BroadcastLog(
            request_id=req1.id, donor_id=d1.id, distance_km=1.1, status="ACCEPTED_PENDING_DONATION",
            sent_at=now - timedelta(minutes=15), responded_at=now - timedelta(minutes=10),
            accepted_at=now - timedelta(minutes=10), checkin_deadline=now + timedelta(hours=1, minutes=50)
        )
        b_log2 = BroadcastLog(
            request_id=req1.id, donor_id=d5.id, distance_km=0.8, status="DECLINED",
            sent_at=now - timedelta(minutes=15), responded_at=now - timedelta(minutes=12)
        )
        b_log3 = BroadcastLog(
            request_id=req1.id, donor_id=d10.id, distance_km=2.5, status="SENT",
            sent_at=now - timedelta(minutes=15)
        )
        session.add_all([b_log1, b_log2, b_log3])

        # Logs for Request 3 (Elena Rostova - AB+)
        b_log4 = BroadcastLog(
            request_id=req3.id, donor_id=d4.id, distance_km=0.5, status="NO_SHOW",
            sent_at=now - timedelta(hours=3), responded_at=now - timedelta(hours=2)
        )
        b_log5 = BroadcastLog(
            request_id=req3.id, donor_id=d7.id, distance_km=45.0, status="SLOT_FILLED",
            sent_at=now - timedelta(hours=1), responded_at=now - timedelta(minutes=30)
        )
        session.add_all([b_log4, b_log5])

        # -------------------------------------------------------------
        # 6. DONATIONS (COMMITTED & VERIFIED)
        # -------------------------------------------------------------

        # Donation for Request 3 (Committed, pending admin verification)
        don_committed = Donation(
            request_id=req3.id, donor_id=d1.id, units_donated=1, status="COMMITTED",
            donated_at=now - timedelta(minutes=20)
        )
        session.add(don_committed)

        # Donation for Request 4 (Verified)
        don_verified = Donation(
            request_id=req4.id, donor_id=d2.id, units_donated=1, status="VERIFIED",
            donated_at=now - timedelta(hours=4), verified_at=now - timedelta(hours=3),
            verified_by_user_id=admin.id
        )
        session.add(don_verified)

        await session.commit()
        print("Database re-seeded with realistic data & edge cases!")
        print("\nSeed Accounts for Testing:")
        print("  Admin:        admin@bloodnet.org / adminpassword123")
        print("  Requestor 1:  requestor@bloodnet.org / requestorpassword123 (Metro Hospital)")
        print("  Requestor 2:  stjude@bloodnet.org / requestorpassword123 (St. Jude)")
        print("  Guest User:   guest_emerg_1@bloodnet.org / guestpass123 (Emergency Guest)")
        print("  Donor 1:      donor1@bloodnet.org / donorpassword123 (B+ Verified & Available)")
        print("  Donor 2:      donor2@bloodnet.org / donorpassword123 (O- Universal Donor)")
        print("  Donor 3:      donor3@bloodnet.org / donorpassword123 (40d Cooldown Excluded)")
        print("  Donor 4:      donor4@bloodnet.org / donorpassword123 (Pending Admin Approval)")
        print("  Donor 5:      donor5@bloodnet.org / donorpassword123 (Marked Unavailable)")
        print("  Donor 6:      donor6@bloodnet.org / donorpassword123 (Broadcasted 2h Ago)")
        print("  Donor 9:      donor9@bloodnet.org / donorpassword123 (85d Cooldown Excluded)")
        print("  Donor 10:     donor10@bloodnet.org / donorpassword123 (91d Cooldown Eligible)")

if __name__ == "__main__":
    asyncio.run(seed_database())
