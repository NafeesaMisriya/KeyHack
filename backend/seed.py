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
        print("Seeding comprehensive dataset & Kochi edge-case records...")
        now = datetime.now(timezone.utc)

        # =============================================================
        # 1. ADMIN USERS (AT LEAST 2)
        # =============================================================
        admin1 = User(
            email="admin@bloodnet.org",
            phone="+10000000000",
            password_hash=hash_password("adminpassword123"),
            role="ADMIN"
        )
        admin2 = User(
            email="admin2@bloodnet.org",
            phone="+10000000090",
            password_hash=hash_password("adminpassword123"),
            role="ADMIN"
        )
        session.add_all([admin1, admin2])

        # =============================================================
        # 2. REQUESTOR USERS (HOSPITALS IN KOCHI, KERALA)
        # =============================================================
        # 1. Medical Trust Hospital (Kochi Center)
        requestor1 = User(
            email="requestor@bloodnet.org",
            phone="+10000000001",
            password_hash=hash_password("requestorpassword123"),
            role="REQUESTOR"
        )
        # 2. St. Jude Children's Hospital
        requestor2 = User(
            email="stjude@bloodnet.org",
            phone="+10000000099",
            password_hash=hash_password("requestorpassword123"),
            role="REQUESTOR"
        )
        # 3. Aster Medcity (Cheranalloor, Kochi)
        hosp_aster = User(
            email="aster@kochihospitals.org",
            phone="+914846699999",
            password_hash=hash_password("hospitalpass123"),
            role="REQUESTOR"
        )
        # 4. Rajagiri Hospital (Aluva, Kochi)
        hosp_rajagiri = User(
            email="rajagiri@kochihospitals.org",
            phone="+914842905000",
            password_hash=hash_password("hospitalpass123"),
            role="REQUESTOR"
        )
        # 5. VPS Lakeshore Hospital (Nettoor, Kochi)
        hosp_lakeshore = User(
            email="lakeshore@kochihospitals.org",
            phone="+914842701032",
            password_hash=hash_password("hospitalpass123"),
            role="REQUESTOR"
        )
        # 6. Amrita Institute of Medical Sciences (Edappally, Kochi)
        hosp_amrita = User(
            email="amrita@kochihospitals.org",
            phone="+914842851234",
            password_hash=hash_password("hospitalpass123"),
            role="REQUESTOR"
        )

        # Guest Emergency Requestor User
        guest_user = User(
            email="guest_emerg_1@bloodnet.org",
            phone="+15550009999",
            password_hash=hash_password("guestpass123"),
            role="REQUESTOR",
            is_guest=True
        )

        session.add_all([requestor1, requestor2, hosp_aster, hosp_rajagiri, hosp_lakeshore, hosp_amrita, guest_user])
        await session.flush()

        # =============================================================
        # 3. DONORS (EXISTING TEST DONORS + KOCHI REALISTIC SPATIAL DONORS)
        # =============================================================

        # --- Existing Base Seed Donors ---
        u1 = User(email="donor1@bloodnet.org", phone="+10000000002", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u1); await session.flush()
        d1 = Donor(
            user_id=u1.id, full_name="John Doe (B+ Verified & Available)", blood_group="B+",
            latitude=12.9800, longitude=77.6000, address="123 Central Park Ave, Metro City",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("AB12345678"),
            verification_status="VERIFIED", is_available=True, weight_kg=72.0, last_donation_date=None
        )

        u2 = User(email="donor2@bloodnet.org", phone="+10000000003", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u2); await session.flush()
        d2 = Donor(
            user_id=u2.id, full_name="Jane Smith (O- Universal Donor)", blood_group="O-",
            latitude=13.0500, longitude=77.6500, address="456 Sunset Blvd, Metro City",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS98765432"),
            verification_status="VERIFIED", is_available=True, weight_kg=61.0,
            last_donation_date=now - timedelta(days=100)
        )

        u3 = User(email="donor3@bloodnet.org", phone="+10000000004", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u3); await session.flush()
        d3 = Donor(
            user_id=u3.id, full_name="Robert Johnson (40d Cooldown Excluded)", blood_group="A+",
            latitude=12.9600, longitude=77.5800, address="789 Pine Street, Metro City",
            gov_id_type="Driver License", gov_id_number_enc=encrypt_gov_id("DL55544433"),
            verification_status="VERIFIED", is_available=True, weight_kg=80.0,
            last_donation_date=now - timedelta(days=40)
        )

        u4 = User(email="donor4@bloodnet.org", phone="+10000000005", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u4); await session.flush()
        d4 = Donor(
            user_id=u4.id, full_name="Alice Williams (Pending Admin Approval)", blood_group="AB+",
            latitude=12.9750, longitude=77.5900, address="101 Maple Drive, Metro City",
            gov_id_type="Aadhaar", gov_id_number_enc=encrypt_gov_id("AADHAAR1234567"),
            verification_status="PENDING", is_available=True, weight_kg=58.0
        )

        u5 = User(email="donor5@bloodnet.org", phone="+10000000006", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u5); await session.flush()
        d5 = Donor(
            user_id=u5.id, full_name="David Miller (Marked Unavailable)", blood_group="B+",
            latitude=12.9720, longitude=77.5950, address="55 Hospital Road, Metro City",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("SSN88877766"),
            verification_status="VERIFIED", is_available=False, weight_kg=75.0
        )

        u6 = User(email="donor6@bloodnet.org", phone="+10000000007", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u6); await session.flush()
        d6 = Donor(
            user_id=u6.id, full_name="Emily Davis (Broadcasted 2h Ago)", blood_group="O+",
            latitude=12.9780, longitude=77.5920, address="33 Oak Lane, Metro City",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS11223344"),
            verification_status="VERIFIED", is_available=True, weight_kg=64.0,
            last_broadcast_at=now - timedelta(hours=2)
        )

        u7 = User(email="donor7@bloodnet.org", phone="+10000000008", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u7); await session.flush()
        d7 = Donor(
            user_id=u7.id, full_name="Michael Brown (45km Distance Boundary)", blood_group="AB-",
            latitude=13.3500, longitude=77.8500, address="Outer Bypass Road, North Suburb",
            gov_id_type="Driver License", gov_id_number_enc=encrypt_gov_id("DL99900011"),
            verification_status="VERIFIED", is_available=True, weight_kg=85.0
        )

        u8 = User(email="donor8@bloodnet.org", phone="+10000000009", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u8); await session.flush()
        d8 = Donor(
            user_id=u8.id, full_name="Sophia Wilson (Rejected Gov ID)", blood_group="A-",
            latitude=12.9700, longitude=77.6000, address="12 River Road, Metro City",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("INVALID1234"),
            verification_status="REJECTED", rejection_reason="Blurry document photo",
            is_available=True, weight_kg=60.0
        )

        u9 = User(email="donor9@bloodnet.org", phone="+10000000010", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u9); await session.flush()
        d9 = Donor(
            user_id=u9.id, full_name="Marcus Vance (85d Cooldown Boundary Excluded)", blood_group="B-",
            latitude=12.9730, longitude=77.5930, address="14 Broadway, Metro City",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS85858585"),
            verification_status="VERIFIED", is_available=True, weight_kg=78.0,
            last_donation_date=now - timedelta(days=85)
        )

        u10 = User(email="donor10@bloodnet.org", phone="+10000000011", password_hash=hash_password("donorpassword123"), role="DONOR")
        session.add(u10); await session.flush()
        d10 = Donor(
            user_id=u10.id, full_name="Victor Stone (91d Cooldown Boundary Eligible)", blood_group="B-",
            latitude=12.9740, longitude=77.5940, address="88 Hillside Terrace, Metro City",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("ID91919191"),
            verification_status="VERIFIED", is_available=True, weight_kg=70.0,
            last_donation_date=now - timedelta(days=91)
        )

        u11 = User(email="manualdemo@bloodnet.org", phone="+10000000012", password_hash=hash_password("manualpass123"), role="DONOR")
        session.add(u11); await session.flush()
        d11 = Donor(
            user_id=u11.id, full_name="Maya Thomas (Manual Location Demo)", blood_group="A+",
            latitude=9.9700, longitude=76.2890, address="Kakkanad, Kochi, Kerala",
            gov_id_type="Aadhaar", gov_id_number_enc=encrypt_gov_id("AADHAAR777777"),
            verification_status="VERIFIED", is_available=True, weight_kg=67.0
        )

        session.add_all([d1, d2, d3, d4, d5, d6, d7, d8, d9, d10, d11])

        # --- KOCHI REALISTIC SPATIAL MATCHING DONORS ---
        # 1. Universal Donor O- (0.5 km from Medical Trust Hospital, MG Road)
        uk1 = User(email="onegdunor@kochidonors.org", phone="+919847000001", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk1); await session.flush()
        dk1 = Donor(
            user_id=uk1.id, full_name="Kiran Kumar (O- Universal Donor 0.5km)", blood_group="O-",
            latitude=9.9680, longitude=76.2880, address="MG Road, Ernakulam South, Kochi",
            gov_id_type="Aadhaar", gov_id_number_enc=encrypt_gov_id("AADHAAR050505"),
            verification_status="VERIFIED", is_available=True, weight_kg=68.0,
            last_donation_date=now - timedelta(days=110)
        )

        # 2. Matching O+ (1.0 km away)
        uk2 = User(email="opositive@kochidonors.org", phone="+919847000002", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk2); await session.flush()
        dk2 = Donor(
            user_id=uk2.id, full_name="Anjali Nair (O+ 1.0km)", blood_group="O+",
            latitude=9.9720, longitude=76.2820, address="Ravipuram, Ernakulam, Kochi",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("KLID10101010"),
            verification_status="VERIFIED", is_available=True, weight_kg=59.0,
            last_donation_date=now - timedelta(days=120)
        )

        # 3. Matching A- (3.0 km away)
        uk3 = User(email="anegative@kochidonors.org", phone="+919847000003", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk3); await session.flush()
        dk3 = Donor(
            user_id=uk3.id, full_name="Rahul Menon (A- 3.0km)", blood_group="A-",
            latitude=9.9400, longitude=76.2950, address="Panampilly Nagar, Kochi",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS30303030"),
            verification_status="VERIFIED", is_available=True, weight_kg=74.0, last_donation_date=None
        )

        # 4. Matching A+ (7.0 km away)
        uk4 = User(email="apositive@kochidonors.org", phone="+919847000004", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk4); await session.flush()
        dk4 = Donor(
            user_id=uk4.id, full_name="Deepa Pillai (A+ 7.0km)", blood_group="A+",
            latitude=10.0050, longitude=76.3100, address="Palarivattom, Kochi",
            gov_id_type="Driver License", gov_id_number_enc=encrypt_gov_id("DL70707070"),
            verification_status="VERIFIED", is_available=True, weight_kg=62.0,
            last_donation_date=now - timedelta(days=95)
        )

        # 5. Matching B- (9.0 km away)
        uk5 = User(email="bnegative@kochidonors.org", phone="+919847000005", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk5); await session.flush()
        dk5 = Donor(
            user_id=uk5.id, full_name="Fahad Ibrahim (B- 9.0km)", blood_group="B-",
            latitude=10.0350, longitude=76.3200, address="Edappally Bypass, Kochi",
            gov_id_type="Aadhaar", gov_id_number_enc=encrypt_gov_id("AADHAAR909090"),
            verification_status="VERIFIED", is_available=True, weight_kg=79.0,
            last_donation_date=now - timedelta(days=105)
        )

        # 6. Matching B+ (15.0 km away)
        uk6 = User(email="bpositive@kochidonors.org", phone="+919847000006", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk6); await session.flush()
        dk6 = Donor(
            user_id=uk6.id, full_name="Siddharth Varma (B+ 15.0km)", blood_group="B+",
            latitude=10.0800, longitude=76.3400, address="Kalamassery, Kochi",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("KLID15151515"),
            verification_status="VERIFIED", is_available=True, weight_kg=76.0, last_donation_date=None
        )

        # 7. Matching AB- (24.0 km away)
        uk7 = User(email="abnegative@kochidonors.org", phone="+919847000007", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk7); await session.flush()
        dk7 = Donor(
            user_id=uk7.id, full_name="Meera Joseph (AB- 24.0km)", blood_group="AB-",
            latitude=10.1400, longitude=76.3900, address="Aluva Town, Kochi",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS24242424"),
            verification_status="VERIFIED", is_available=True, weight_kg=65.0,
            last_donation_date=now - timedelta(days=150)
        )

        # 8. Universal Recipient AB+ (49.0 km away)
        uk8 = User(email="abrecipient@kochidonors.org", phone="+919847000008", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk8); await session.flush()
        dk8 = Donor(
            user_id=uk8.id, full_name="Arjun Nambiar (AB+ Recipient 49.0km)", blood_group="AB+",
            latitude=10.3200, longitude=76.5000, address="Angamaly Bypass, Kochi Outskirts",
            gov_id_type="Driver License", gov_id_number_enc=encrypt_gov_id("DL49494949"),
            verification_status="VERIFIED", is_available=True, weight_kg=82.0,
            last_donation_date=now - timedelta(days=100)
        )

        # --- KOCHI NON-MATCHING & FILTER TESTING DONORS ---
        # 9. Unavailable Donor
        uk9 = User(email="unavailable_kc@kochidonors.org", phone="+919847000009", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk9); await session.flush()
        dk9 = Donor(
            user_id=uk9.id, full_name="Neeraj Sharma (Marked Unavailable)", blood_group="B+",
            latitude=9.9650, longitude=76.2870, address="Marine Drive, Kochi",
            gov_id_type="Aadhaar", gov_id_number_enc=encrypt_gov_id("AADHAAR000999"),
            verification_status="VERIFIED", is_available=False, weight_kg=73.0
        )

        # 10. Pending Verification
        uk10 = User(email="pending_kc@kochidonors.org", phone="+919847000010", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk10); await session.flush()
        dk10 = Donor(
            user_id=uk10.id, full_name="Lakshmi Prabhu (Pending Approval)", blood_group="O+",
            latitude=9.9670, longitude=76.2890, address="Kaloor, Kochi",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("KLID0001010"),
            verification_status="PENDING", is_available=True, weight_kg=57.0
        )

        # 11. Rejected Gov ID
        uk11 = User(email="rejected_kc@kochidonors.org", phone="+919847000011", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk11); await session.flush()
        dk11 = Donor(
            user_id=uk11.id, full_name="Gokul Krishnan (Rejected Gov ID)", blood_group="A+",
            latitude=9.9660, longitude=76.2850, address="Vyttila, Kochi",
            gov_id_type="Driver License", gov_id_number_enc=encrypt_gov_id("INVALID999"),
            verification_status="REJECTED", rejection_reason="Illegible ID document",
            is_available=True, weight_kg=68.0
        )

        # 12. Boundary Cooldown 89 Days (EXCLUDED by 90d rule)
        uk12 = User(email="cooldown89@kochidonors.org", phone="+919847000012", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk12); await session.flush()
        dk12 = Donor(
            user_id=uk12.id, full_name="Mathew Thomas (89d Cooldown Excluded)", blood_group="B+",
            latitude=9.9640, longitude=76.2865, address="Kadavanthra, Kochi",
            gov_id_type="Passport", gov_id_number_enc=encrypt_gov_id("PASS89898989"),
            verification_status="VERIFIED", is_available=True, weight_kg=77.0,
            last_donation_date=now - timedelta(days=89)
        )

        # 13. Exactly 90 Days Cooldown (ELIGIBLE)
        uk13 = User(email="cooldown90@kochidonors.org", phone="+919847000013", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk13); await session.flush()
        dk13 = Donor(
            user_id=uk13.id, full_name="Suraj George (Exactly 90d Cooldown Eligible)", blood_group="O+",
            latitude=9.9642, longitude=76.2862, address="South Railway Station Rd, Kochi",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("KLID90909090"),
            verification_status="VERIFIED", is_available=True, weight_kg=71.0,
            last_donation_date=now - timedelta(days=90)
        )

        # 14. 91 Days Cooldown (ELIGIBLE)
        uk14 = User(email="cooldown91@kochidonors.org", phone="+919847000014", password_hash=hash_password("donorpass123"), role="DONOR")
        session.add(uk14); await session.flush()
        dk14 = Donor(
            user_id=uk14.id, full_name="Harish Patel (91d Cooldown Eligible)", blood_group="A-",
            latitude=9.9648, longitude=76.2858, address="Pullepady, Kochi",
            gov_id_type="Aadhaar", gov_id_number_enc=encrypt_gov_id("AADHAAR919191"),
            verification_status="VERIFIED", is_available=True, weight_kg=69.0,
            last_donation_date=now - timedelta(days=91)
        )

        # 15. Inactive Account (Soft-Deleted)
        uk15 = User(email="inactive_user@kochidonors.org", phone="+919847000015", password_hash=hash_password("donorpass123"), role="DONOR", is_active=False)
        session.add(uk15); await session.flush()
        dk15 = Donor(
            user_id=uk15.id, full_name="Anonymized Inactive Donor", blood_group="B+",
            latitude=9.9600, longitude=76.2800, address="Anonymized Address",
            gov_id_type="National ID", gov_id_number_enc=encrypt_gov_id("ANONYMIZED"),
            verification_status="VERIFIED", is_available=False, is_deleted=True, weight_kg=70.0
        )

        session.add_all([dk1, dk2, dk3, dk4, dk5, dk6, dk7, dk8, dk9, dk10, dk11, dk12, dk13, dk14, dk15])
        await session.flush()

        # =============================================================
        # 4. BLOOD REQUESTS (COVERING ALL 10 TEST REQUEST SCENARIOS)
        # =============================================================

        # Base Request 1: Sarah Connor (B+ OPEN for requestor1 at Metro City)
        req1_hash = generate_request_hash(requestor1.id, "Sarah Connor", "B+")
        req1 = BloodRequest(
            requestor_id=requestor1.id, patient_name="Sarah Connor", blood_group="B+",
            units_needed=2, units_committed=0, units_fulfilled=0, hospital_name="Metro City General Hospital",
            latitude=12.9716, longitude=77.5946, urgency_level="NORMAL", status="OPEN",
            emergency_activated=False, request_hash=req1_hash,
            blood_needed_by=now + timedelta(minutes=45),
            created_at=now, expires_at=now + timedelta(hours=24)
        )

        # Request 1: Emergency B+, 2 units, needed within 1 hour
        req_k1_hash = generate_request_hash(hosp_aster.id, "Priya Sundaram", "B+")
        req_k1 = BloodRequest(
            requestor_id=hosp_aster.id, patient_name="Priya Sundaram", blood_group="B+",
            units_needed=2, units_committed=0, units_fulfilled=0, hospital_name="Aster Medcity",
            latitude=10.0435, longitude=76.2730, urgency_level="CRITICAL_EMERGENCY", status="OPEN",
            emergency_activated=True, request_hash=req_k1_hash,
            blood_needed_by=now + timedelta(minutes=45),
            created_at=now, expires_at=now + timedelta(hours=12)
        )

        # Request 2: O-, 1 unit, only universal donor matches
        req_k2_hash = generate_request_hash(hosp_lakeshore.id, "Baby Ethan", "O-")
        req_k2 = BloodRequest(
            requestor_id=hosp_lakeshore.id, patient_name="Baby Ethan", blood_group="O-",
            units_needed=1, units_committed=0, units_fulfilled=0, hospital_name="VPS Lakeshore Hospital",
            latitude=9.9230, longitude=76.3140, urgency_level="NORMAL", status="OPEN",
            emergency_activated=False, request_hash=req_k2_hash,
            blood_needed_by=now + timedelta(hours=6),
            created_at=now, expires_at=now + timedelta(hours=24)
        )

        # Request 3: AB+, 4 units, many donors match (In Progress)
        req_k3_hash = generate_request_hash(hosp_amrita.id, "Commander Rajesh", "AB+")
        req_k3 = BloodRequest(
            requestor_id=hosp_amrita.id, patient_name="Commander Rajesh", blood_group="AB+",
            units_needed=4, units_committed=1, units_fulfilled=1, hospital_name="Amrita Institute of Medical Sciences",
            latitude=10.0320, longitude=76.2990, urgency_level="HIGH", status="IN_PROGRESS",
            emergency_activated=False, request_hash=req_k3_hash,
            blood_needed_by=now + timedelta(hours=18),
            created_at=now - timedelta(hours=2), expires_at=now + timedelta(hours=22)
        )

        # Request 4: A+, 2 units, Medium Priority
        req_k4_hash = generate_request_hash(hosp_rajagiri.id, "Anitha Kurup", "A+")
        req_k4 = BloodRequest(
            requestor_id=hosp_rajagiri.id, patient_name="Anitha Kurup", blood_group="A+",
            units_needed=2, units_committed=0, units_fulfilled=0, hospital_name="Rajagiri Hospital",
            latitude=10.0935, longitude=76.3620, urgency_level="NORMAL", status="OPEN",
            emergency_activated=False, request_hash=req_k4_hash,
            blood_needed_by=now + timedelta(hours=12),
            created_at=now, expires_at=now + timedelta(hours=24)
        )

        # Request 5: B-, 1 unit, Boundary Distance Testing
        req_k5_hash = generate_request_hash(requestor1.id, "Alexander Wright", "B-")
        req_k5 = BloodRequest(
            requestor_id=requestor1.id, patient_name="Alexander Wright", blood_group="B-",
            units_needed=1, units_committed=0, units_fulfilled=0, hospital_name="Medical Trust Hospital",
            latitude=9.9645, longitude=76.2860, urgency_level="NORMAL", status="OPEN",
            emergency_activated=False, request_hash=req_k5_hash,
            blood_needed_by=now + timedelta(hours=24),
            created_at=now, expires_at=now + timedelta(hours=24)
        )

        # Request 6: Already Fulfilled (O+, 2/2 fulfilled)
        req_k6_hash = generate_request_hash(hosp_lakeshore.id, "Kavya Reddy", "O+")
        req_k6 = BloodRequest(
            requestor_id=hosp_lakeshore.id, patient_name="Kavya Reddy", blood_group="O+",
            units_needed=2, units_committed=0, units_fulfilled=2, hospital_name="VPS Lakeshore Hospital",
            latitude=9.9230, longitude=76.3140, urgency_level="NORMAL", status="FULFILLED",
            emergency_activated=False, request_hash=req_k6_hash,
            blood_needed_by=None,
            created_at=now - timedelta(hours=8), expires_at=now + timedelta(hours=16)
        )

        # Request 7: Cancelled (A-)
        req_k7_hash = generate_request_hash(hosp_aster.id, "Manoj Kumar", "A-")
        req_k7 = BloodRequest(
            requestor_id=hosp_aster.id, patient_name="Manoj Kumar", blood_group="A-",
            units_needed=1, units_committed=0, units_fulfilled=0, hospital_name="Aster Medcity",
            latitude=10.0435, longitude=76.2730, urgency_level="NORMAL", status="CANCELLED",
            emergency_activated=False, request_hash=req_k7_hash,
            blood_needed_by=None,
            created_at=now - timedelta(hours=4), expires_at=now + timedelta(hours=20)
        )

        # Request 8: Expired (AB-)
        req_k8_hash = generate_request_hash(hosp_rajagiri.id, "David Wilson", "AB-")
        req_k8 = BloodRequest(
            requestor_id=hosp_rajagiri.id, patient_name="David Wilson", blood_group="AB-",
            units_needed=2, units_committed=0, units_fulfilled=0, hospital_name="Rajagiri Hospital",
            latitude=10.0935, longitude=76.3620, urgency_level="NORMAL", status="EXPIRED",
            emergency_activated=False, request_hash=req_k8_hash,
            blood_needed_by=now - timedelta(hours=2),
            created_at=now - timedelta(hours=30), expires_at=now - timedelta(hours=6)
        )

        # Request 9: Active Broadcasting (B+, 3 units, 1 committed)
        req_k9_hash = generate_request_hash(hosp_amrita.id, "Sneha Elizabeth", "B+")
        req_k9 = BloodRequest(
            requestor_id=hosp_amrita.id, patient_name="Sneha Elizabeth", blood_group="B+",
            units_needed=3, units_committed=1, units_fulfilled=0, hospital_name="Amrita Institute of Medical Sciences",
            latitude=10.0320, longitude=76.2990, urgency_level="HIGH", status="IN_PROGRESS",
            emergency_activated=False, request_hash=req_k9_hash,
            blood_needed_by=now + timedelta(hours=5),
            created_at=now - timedelta(minutes=30), expires_at=now + timedelta(hours=23.5)
        )

        # Request 10: Critical Emergency Needed in 25 Mins (Triggers Scheduler Escalation)
        req_k10_hash = generate_request_hash(requestor1.id, "Emergency Trauma Patient X", "A+")
        req_k10 = BloodRequest(
            requestor_id=requestor1.id, patient_name="Emergency Trauma Patient X", blood_group="A+",
            units_needed=2, units_committed=0, units_fulfilled=0, hospital_name="Medical Trust Hospital",
            latitude=9.9645, longitude=76.2860, urgency_level="HIGH", status="OPEN",
            emergency_activated=False, request_hash=req_k10_hash,
            blood_needed_by=now + timedelta(minutes=25),  # Within 30 mins -> Triggers scheduler escalation!
            created_at=now, expires_at=now + timedelta(hours=12)
        )

        req_manual_hash = generate_request_hash(requestor1.id, "Manual Location Demo", "A+")
        req_manual = BloodRequest(
            requestor_id=requestor1.id, patient_name="Manual Location Demo", blood_group="A+",
            units_needed=2, units_committed=0, units_fulfilled=0, hospital_name="Kakkanad General Hospital",
            latitude=9.9700, longitude=76.2890, urgency_level="HIGH", status="OPEN",
            emergency_activated=False, request_hash=req_manual_hash,
            blood_needed_by=now + timedelta(hours=8),
            created_at=now, expires_at=now + timedelta(hours=24)
        )

        session.add_all([req1, req_k1, req_k2, req_k3, req_k4, req_k5, req_k6, req_k7, req_k8, req_k9, req_k10, req_manual])
        await session.flush()

        # =============================================================
        # 5. BROADCAST LOGS (COVERING SENT, SEEN, DECLINED, ACCEPTED, NO_SHOW, SLOT_FILLED)
        # =============================================================
        b_k1 = BroadcastLog(
            request_id=req_k1.id, donor_id=dk6.id, distance_km=15.0, status="ACCEPTED_PENDING_DONATION",
            sent_at=now - timedelta(minutes=15), responded_at=now - timedelta(minutes=10),
            accepted_at=now - timedelta(minutes=10), checkin_deadline=now + timedelta(hours=1, minutes=50)
        )
        b_k2 = BroadcastLog(
            request_id=req_k1.id, donor_id=dk9.id, distance_km=0.8, status="DECLINED",
            sent_at=now - timedelta(minutes=15), responded_at=now - timedelta(minutes=12)
        )
        b_k3 = BroadcastLog(
            request_id=req_k2.id, donor_id=dk1.id, distance_km=5.2, status="SEEN",
            sent_at=now - timedelta(minutes=20), responded_at=now - timedelta(minutes=5)
        )
        b_k4 = BroadcastLog(
            request_id=req_k3.id, donor_id=dk8.id, distance_km=32.0, status="ACCEPTED_PENDING_DONATION",
            sent_at=now - timedelta(hours=1), responded_at=now - timedelta(minutes=45),
            accepted_at=now - timedelta(minutes=45), checkin_deadline=now + timedelta(hours=1, minutes=15)
        )
        b_k5 = BroadcastLog(
            request_id=req_k3.id, donor_id=dk4.id, distance_km=3.5, status="NO_SHOW",
            sent_at=now - timedelta(hours=3), responded_at=now - timedelta(hours=2)
        )
        b_k6 = BroadcastLog(
            request_id=req_k3.id, donor_id=dk2.id, distance_km=7.8, status="SLOT_FILLED",
            sent_at=now - timedelta(hours=1), responded_at=now - timedelta(minutes=30)
        )
        b_k7 = BroadcastLog(
            request_id=req_k9.id, donor_id=dk6.id, distance_km=6.5, status="SENT",
            sent_at=now - timedelta(minutes=25)
        )
        b_manual = BroadcastLog(
            request_id=req_manual.id, donor_id=d11.id, distance_km=4.2, status="SENT",
            sent_at=now - timedelta(minutes=8)
        )

        session.add_all([b_k1, b_k2, b_k3, b_k4, b_k5, b_k6, b_k7, b_manual])

        # =============================================================
        # 6. DONATIONS (VERIFIED, COMMITTED & REJECTED)
        # =============================================================
        # Verified Donation for Request 3 (Amrita)
        don_k1 = Donation(
            request_id=req_k3.id, donor_id=dk1.id, units_donated=1, status="VERIFIED",
            donated_at=now - timedelta(hours=2), verified_at=now - timedelta(hours=1),
            verified_by_user_id=admin1.id
        )
        # Verified Donation 1 for Request 6 (Fulfilled)
        don_k2 = Donation(
            request_id=req_k6.id, donor_id=dk2.id, units_donated=1, status="VERIFIED",
            donated_at=now - timedelta(hours=6), verified_at=now - timedelta(hours=5),
            verified_by_user_id=admin2.id
        )
        # Verified Donation 2 for Request 6 (Fulfilled)
        don_k3 = Donation(
            request_id=req_k6.id, donor_id=dk13.id, units_donated=1, status="VERIFIED",
            donated_at=now - timedelta(hours=5), verified_at=now - timedelta(hours=4),
            verified_by_user_id=admin1.id
        )
        # Committed Pending Donation for Request 9
        don_k4 = Donation(
            request_id=req_k9.id, donor_id=dk6.id, units_donated=1, status="COMMITTED",
            donated_at=now - timedelta(minutes=10)
        )

        session.add_all([don_k1, don_k2, don_k3, don_k4])

        await session.commit()
        print("Database successfully seeded with full Kochi dataset & edge cases!")

if __name__ == "__main__":
    asyncio.run(seed_database())
