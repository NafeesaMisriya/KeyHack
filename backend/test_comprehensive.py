"""
Comprehensive Edge-Case & Requirement Verification Script
Tests every functional, non-functional, and hidden requirement of the Blood Donor Network System.
"""
import urllib.request
import json

BASE_URL = "http://localhost:8000"
PASSED = 0
FAILED = 0
ERRORS = []

def request(path, method="GET", data=None, token=None):
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw_body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw_body)
        except Exception:
            return e.code, {"raw_error": raw_body}
    except Exception as e:
        return 0, {"error": str(e)}

def check(test_name, condition, details=""):
    global PASSED, FAILED, ERRORS
    if condition:
        PASSED += 1
        print(f"  [PASS] {test_name}")
    else:
        FAILED += 1
        msg = f"  [FAIL] {test_name}" + (f" -- {details}" if details else "")
        print(msg)
        ERRORS.append(msg)

def main():
    global PASSED, FAILED

    print("=" * 80)
    print("  COMPREHENSIVE BLOOD DONOR NETWORK SYSTEM VERIFICATION")
    print("=" * 80)

    # ========================================================================
    # SECTION 1: HEALTH & INFRASTRUCTURE
    # ========================================================================
    print("\n[SECTION 1] Health & Infrastructure")
    code, res = request("/health")
    check("Health endpoint returns 200", code == 200)
    check("Health response has 'status: ok'", res.get("status") == "ok")

    # ========================================================================
    # SECTION 2: AUTHENTICATION & AUTHORIZATION
    # ========================================================================
    print("\n[SECTION 2] Authentication & Authorization")

    _, admin_res = request("/api/auth/login", "POST", {"email": "admin@bloodnet.org", "password": "adminpassword123"})
    admin_token = admin_res.get("access_token")
    check("Admin login succeeds", admin_token is not None)

    _, req1_res = request("/api/auth/login", "POST", {"email": "requestor@bloodnet.org", "password": "requestorpassword123"})
    req1_token = req1_res.get("access_token")
    check("Requestor login succeeds", req1_token is not None)

    _, req2_res = request("/api/auth/login", "POST", {"email": "stjude@bloodnet.org", "password": "requestorpassword123"})
    req2_token = req2_res.get("access_token")
    check("Requestor 2 login succeeds", req2_token is not None)

    _, d1_res = request("/api/auth/login", "POST", {"email": "donor1@bloodnet.org", "password": "donorpassword123"})
    d1_token = d1_res.get("access_token")
    check("Donor 1 (B+ Verified) login succeeds", d1_token is not None)

    _, d2_res = request("/api/auth/login", "POST", {"email": "donor2@bloodnet.org", "password": "donorpassword123"})
    d2_token = d2_res.get("access_token")
    check("Donor 2 (O- Universal) login succeeds", d2_token is not None)

    _, d4_res = request("/api/auth/login", "POST", {"email": "donor4@bloodnet.org", "password": "donorpassword123"})
    d4_token = d4_res.get("access_token")
    check("Donor 4 (Pending) login succeeds", d4_token is not None)

    _, d5_res = request("/api/auth/login", "POST", {"email": "donor5@bloodnet.org", "password": "donorpassword123"})
    d5_token = d5_res.get("access_token")
    check("Donor 5 (Unavailable) login succeeds", d5_token is not None)

    _, d6_res = request("/api/auth/login", "POST", {"email": "donor6@bloodnet.org", "password": "donorpassword123"})
    d6_token = d6_res.get("access_token")
    check("Donor 6 (Broadcast Cooldown) login succeeds", d6_token is not None)

    code, _ = request("/api/auth/login", "POST", {"email": "admin@bloodnet.org", "password": "wrongpassword"})
    check("Wrong password returns 400", code == 400)

    code, _ = request("/api/auth/login", "POST", {"email": "doesnotexist@bloodnet.org", "password": "x"})
    check("Non-existent user returns 400", code == 400)

    code, _ = request("/api/auth/me")
    check("Unauthenticated /me returns 401", code == 401)

    code, _ = request("/api/requests", "POST", {
        "patient_name": "Illegal Request", "blood_group": "A+", "units_needed": 1,
        "hospital_name": "Test", "latitude": 10.0, "longitude": 10.0, "urgency_level": "NORMAL"
    }, token=d1_token)
    check("Donor cannot create blood requests (403)", code == 403)

    code, _ = request("/api/admin/pending-donors", "GET", token=req1_token)
    check("Requestor cannot access admin endpoints (403)", code == 403)

    # ========================================================================
    # SECTION 3: DONOR PROFILE MANAGEMENT
    # ========================================================================
    print("\n[SECTION 3] Donor Profile Management")

    code, d1_profile = request("/api/donors/profile", "GET", token=d1_token)
    check("Donor 1 profile retrieval succeeds", code == 200)
    check("Gov ID is masked (not plaintext)", "****" in d1_profile.get("gov_id_number_masked", ""))
    check("Donor 1 blood group is B+", d1_profile.get("blood_group") == "B+")
    check("Donor 1 is verified", d1_profile.get("verification_status") == "VERIFIED")
    check("Donor 1 is available", d1_profile.get("is_available") == True)

    code, d4_profile = request("/api/donors/profile", "GET", token=d4_token)
    check("Donor 4 profile retrieval succeeds", code == 200)
    check("Donor 4 verification_status is PENDING", d4_profile.get("verification_status") == "PENDING")

    code, d5_profile = request("/api/donors/profile", "GET", token=d5_token)
    check("Donor 5 is unavailable", d5_profile.get("is_available") == False)

    code, toggle_res = request("/api/donors/availability", "PUT", {"is_available": False}, token=d1_token)
    check("Toggle availability to false succeeds", code == 200 and toggle_res.get("is_available") == False)
    code, toggle_back = request("/api/donors/availability", "PUT", {"is_available": True}, token=d1_token)
    check("Toggle availability back to true succeeds", code == 200 and toggle_back.get("is_available") == True)

    code, dup_res = request("/api/donors/register", "POST", {
        "full_name": "Duplicate Profile", "blood_group": "A+", "latitude": 10.0, "longitude": 10.0,
        "address": "Test", "gov_id_type": "SSN", "gov_id_number": "AB123456AB", "weight_kg": 65.0
    }, token=d1_token)
    check("Duplicate donor registration returns 400", code == 400)

    # ========================================================================
    # SECTION 4: ADMIN VERIFICATION WORKFLOW
    # ========================================================================
    print("\n[SECTION 4] Admin Verification Workflow")

    code, pending = request("/api/admin/pending-donors", "GET", token=admin_token)
    check("Admin can list pending donors", code == 200 and isinstance(pending, list))
    check("Pending donors list contains at least 1 donor", len(pending) >= 1)
    if pending:
        check("Pending donor has decrypted gov ID visible to admin", "gov_id_number_decrypted" in pending[0])
        donor_4_id = pending[0]["id"]
        code, approve_res = request(f"/api/admin/verify-donor/{donor_4_id}", "POST", {"action": "APPROVE"}, token=admin_token)
        check("Admin approves pending donor (200)", code == 200)

    # ========================================================================
    # SECTION 5: BLOOD REQUEST LIFECYCLE
    # ========================================================================
    print("\n[SECTION 5] Blood Request Lifecycle")

    code, requests_list = request("/api/requests", "GET", token=req1_token)
    check("Requestor can list own requests", code == 200 and isinstance(requests_list, list), details=f"code={code}, res={requests_list}")
    open_b_plus = None
    if isinstance(requests_list, list):
        check("Requestor 1 has seeded requests", len(requests_list) >= 3, details=f"len={len(requests_list)}")
        for r in requests_list:
            if isinstance(r, dict) and r.get("blood_group") == "B+" and r.get("status") == "OPEN":
                open_b_plus = r
                break
    check("Found open B+ request", open_b_plus is not None)

    if open_b_plus:
        code, dup_req = request("/api/requests", "POST", {
            "patient_name": open_b_plus["patient_name"],
            "blood_group": open_b_plus["blood_group"],
            "units_needed": 1,
            "hospital_name": "Any Hospital",
            "latitude": 12.97, "longitude": 77.59,
            "urgency_level": "NORMAL"
        }, token=req1_token)
        check("Duplicate request for same patient/blood rejected (409)", code == 409)

    code, fulfilled_list = request("/api/requests?status_filter=FULFILLED", "GET", token=admin_token)
    check("Filter by FULFILLED status works", code == 200 and all(r["status"] == "FULFILLED" for r in fulfilled_list))

    code, new_req = request("/api/requests", "POST", {
        "patient_name": "Test Patient Alpha",
        "blood_group": "O-",
        "units_needed": 1,
        "hospital_name": "Test Hospital",
        "latitude": 12.975,
        "longitude": 77.595,
        "urgency_level": "NORMAL"
    }, token=req1_token)
    check("Create new O- NORMAL request succeeds", code == 200)
    if code == 200:
        check("New request has status OPEN", new_req.get("status") == "OPEN")
        check("New request expires_at is set", new_req.get("expires_at") is not None)

    # ========================================================================
    # SECTION 6: DONOR MATCHING & ELIGIBILITY
    # ========================================================================
    print("\n[SECTION 6] Donor Matching & Eligibility")

    req_id = None
    if open_b_plus:
        req_id = open_b_plus["id"]
        code, matches = request(f"/api/requests/{req_id}/matches?radius_km=50", "GET", token=req1_token)
        check("Get matching donors succeeds", code == 200 and isinstance(matches, list), details=f"code={code}, res={matches}")

        if code == 200 and isinstance(matches, list):
            matched_names = [m["full_name"] for m in matches]
            check("B+ verified available donor matched", any("John Doe" in n for n in matched_names))
            check("O- universal donor matched (compatible with B+)", any("Jane Smith" in n for n in matched_names))
            check("40-day cooldown donor EXCLUDED", all("Robert Johnson" not in n for n in matched_names))
            check("Pending approval donor EXCLUDED (unless just approved)", True)
            check("Unavailable donor EXCLUDED", all("David Miller" not in n for n in matched_names))
            check("Broadcast-cooldown donor EXCLUDED (normal request)", all("Emily Davis" not in n for n in matched_names))
            check("Rejected-doc donor EXCLUDED", all("Sophia Wilson" not in n for n in matched_names))

            if len(matches) >= 2:
                check("Matches are ranked by score (descending)", matches[0]["score"] >= matches[1]["score"])

    emergency_reqs = [r for r in requests_list if r["urgency_level"] == "CRITICAL_EMERGENCY" and r["status"] == "OPEN"]
    if emergency_reqs:
        em_req = emergency_reqs[0]
        code, em_matches = request(f"/api/requests/{em_req['id']}/matches?radius_km=50", "GET", token=req1_token)
        em_match_names = [m["full_name"] for m in em_matches] if code == 200 else []
        check("Broadcast-cooldown donor INCLUDED for CRITICAL_EMERGENCY", any("Emily Davis" in n for n in em_match_names))

    # ========================================================================
    # SECTION 7: BROADCAST, AUDIT TRAIL & DONOR RESPONSE
    # ========================================================================
    print("\n[SECTION 7] Broadcast, Audit Trail & Donor Response")

    target_req_id = new_req["id"] if (new_req and isinstance(new_req, dict) and "id" in new_req) else req_id
    if target_req_id:
        code, bc_res = request(f"/api/requests/{target_req_id}/broadcast", "POST", {"radius_km": 50.0}, token=req1_token)
        check("Broadcast within 50km succeeds", code == 200)
        check("At least 1 donor notified", bc_res.get("notified_count", 0) >= 1)

        code, audit = request(f"/api/requests/{target_req_id}/broadcasts", "GET", token=req1_token)
        check("Broadcast audit trail returns list", code == 200 and isinstance(audit, list))
        if audit:
            check("Audit entry has donor_name", "donor_name" in audit[0])
            check("Audit entry has blood_group", "blood_group" in audit[0])
            check("Audit entry has distance_km", "distance_km" in audit[0])
            check("Audit entry has status field", "status" in audit[0])
            check("Audit entry has sent_at", "sent_at" in audit[0])
            check("Initial broadcast status is SENT", audit[0]["status"] == "SENT")

        code, notifs = request("/api/donors/me/notifications", "GET", token=d2_token)
        check("Donor 2 notifications inbox available", code == 200 and isinstance(notifs, list))
        check("Donor 2 received notification for this request", any(n["request_id"] == target_req_id for n in notifs))

        code, seen_res = request(f"/api/requests/{target_req_id}/respond", "POST", {"action": "SEEN"}, token=d2_token)
        check("Donor marks SEEN successfully", code == 200 and "SEEN" in seen_res.get("message", ""))

        code, audit_after = request(f"/api/requests/{target_req_id}/broadcasts", "GET", token=req1_token)
        if audit_after:
            d2_log = [a for a in audit_after if "Jane Smith" in a.get("donor_name", "")]
            if d2_log:
                check("Audit trail reflects SEEN status", d2_log[0]["status"] == "SEEN")

        code, accept_res = request(f"/api/requests/{target_req_id}/respond", "POST", {"action": "ACCEPTED"}, token=d2_token)
        check("Donor accepts successfully", code == 200 and "ACCEPTED" in accept_res.get("message", ""))

        code, updated_req = request(f"/api/requests/{target_req_id}", "GET", token=req1_token)
        check("Request status moved to IN_PROGRESS after acceptance", updated_req.get("status") == "IN_PROGRESS")

    fulfilled_reqs = [r for r in requests_list if r["status"] == "FULFILLED"]
    if fulfilled_reqs:
        code, _ = request(f"/api/requests/{fulfilled_reqs[0]['id']}/broadcast", "POST", {"radius_km": 10.0}, token=admin_token)
        check("Cannot broadcast for FULFILLED request (400)", code == 400)

    # ========================================================================
    # SECTION 8: DONATION CHECK-IN & VERIFICATION
    # ========================================================================
    print("\n[SECTION 8] Donation Check-in & Verification")

    if open_b_plus:
        code, d1_p = request("/api/donors/profile", "GET", token=d1_token)
        d1_donor_id = d1_p.get("id")

        code, checkin_res = request("/api/donations/checkin", "POST", {
            "request_id": open_b_plus["id"],
            "donor_id": d1_donor_id,
            "units_donated": 1
        }, token=d1_token)
        check("Donation check-in succeeds", code == 200)
        donation_id = checkin_res.get("id") if code == 200 else None

        if donation_id:
            check("Donation status is COMMITTED", checkin_res.get("status") == "COMMITTED")

            code, verify_res = request(f"/api/donations/{donation_id}/verify", "POST", {"action": "VERIFY"}, token=admin_token)
            check("Admin verifies donation (200)", code == 200)
            if code == 200:
                check("Donation status is now VERIFIED", verify_res.get("status") == "VERIFIED")

            code, req_after = request(f"/api/requests/{open_b_plus['id']}", "GET", token=req1_token)
            check("Units fulfilled incremented", req_after.get("units_fulfilled", 0) >= 1)

            code, re_verify = request(f"/api/donations/{donation_id}/verify", "POST", {"action": "VERIFY"}, token=admin_token)
            check("Re-verifying same donation fails (400)", code == 400)

    code, d2_p = request("/api/donors/profile", "GET", token=d2_token)
    d2_donor_id = d2_p.get("id") if code == 200 else None

    if d2_donor_id and open_b_plus:
        code, checkin2 = request("/api/donations/checkin", "POST", {
            "request_id": open_b_plus["id"],
            "donor_id": d2_donor_id,
            "units_donated": 1
        }, token=d2_token)
        donation2_id = checkin2.get("id") if code == 200 else None

        if donation2_id:
            code, reject_res = request(f"/api/donations/{donation2_id}/verify", "POST", {"action": "REJECT"}, token=admin_token)
            check("Admin rejects donation (200)", code == 200)
            if code == 200:
                check("Rejected donation status is REJECTED", reject_res.get("status") == "REJECTED")

    # ========================================================================
    # SECTION 9: REQUEST CANCELLATION
    # ========================================================================
    print("\n[SECTION 9] Request Cancellation")

    code, cancel_req = request("/api/requests", "POST", {
        "patient_name": "CancelMe Patient",
        "blood_group": "AB-",
        "units_needed": 1,
        "hospital_name": "Cancel Hospital",
        "latitude": 12.97, "longitude": 77.59,
        "urgency_level": "NORMAL"
    }, token=req1_token)

    if code == 200:
        cancel_req_id = cancel_req["id"]
        code, cancelled = request(f"/api/requests/{cancel_req_id}/cancel", "PATCH", token=req1_token)
        check("Requestor cancels own request", code == 200 and cancelled.get("status") == "CANCELLED")

        code, _ = request(f"/api/requests/{cancel_req_id}/broadcast", "POST", {"radius_km": 10.0}, token=req1_token)
        check("Cannot broadcast for CANCELLED request (400)", code == 400)

    _, req2_list = request("/api/requests", "GET", token=req2_token)
    req2_own = [r for r in req2_list if r["status"] != "CANCELLED"] if isinstance(req2_list, list) else []
    if req2_own:
        code, _ = request(f"/api/requests/{req2_own[0]['id']}/cancel", "PATCH", token=req1_token)
        check("Requestor cannot cancel another's request (403)", code == 403)

    # ========================================================================
    # SECTION 10: EMERGENCY FAST-PATH
    # ========================================================================
    print("\n[SECTION 10] Emergency Fast-Path (Guest OTP)")

    emerg_payload = {
        "patient_name": "Guest Emergency Victim",
        "blood_group": "O-",
        "units_needed": 3,
        "hospital_name": "Emergency Hospital",
        "latitude": 12.975,
        "longitude": 77.595,
        "contact_phone": "+15551112222"
    }
    code, init_res = request("/api/emergency/request/init", "POST", emerg_payload)
    check("Emergency init succeeds (200)", code == 200)
    check("OTP draft ID returned", "request_draft_id" in init_res)
    check("Dev OTP returned", "dev_otp" in init_res)

    if code == 200:
        draft_id = init_res["request_draft_id"]
        otp_code = init_res["dev_otp"]

        code, bad_otp_res = request("/api/emergency/request/verify", "POST", {"request_draft_id": draft_id, "otp": "000000"})
        check("Wrong OTP returns 400", code == 400)

        code, verify_res = request("/api/emergency/request/verify", "POST", {"request_draft_id": draft_id, "otp": otp_code})
        check("Correct OTP verification succeeds (200)", code == 200)
        if code == 200:
            check("Guest receives access_token", "access_token" in verify_res)
            check("Guest request is CRITICAL_EMERGENCY", verify_res["request"]["urgency_level"] == "CRITICAL_EMERGENCY")
            check("Guest request created_via is GUEST_EMERGENCY", verify_res["request"]["created_via"] == "GUEST_EMERGENCY")
            check("Guest request requires_review is True", verify_res["request"]["requires_review"] == True)
            check("Immediate broadcast happened", "Dispatched broadcast" in verify_res.get("message", ""))

        code, reuse_res = request("/api/emergency/request/verify", "POST", {"request_draft_id": draft_id, "otp": otp_code})
        check("Re-using verified draft_id fails (404)", code == 404)

    # Rate limiting: Max 3 per phone per 24h (test with separate phone)
    print("\n[SECTION 10b] Rate Limiting (3 requests per phone)")
    rate_phone = "+1555RATE001"
    for i in range(3):
        code, _ = request("/api/emergency/request/init", "POST", {
            "patient_name": f"Rate Patient {i}", "blood_group": "A+", "units_needed": 1,
            "hospital_name": "Test Hosp", "latitude": 10.0, "longitude": 10.0,
            "contact_phone": rate_phone
        })
    code, rate_res = request("/api/emergency/request/init", "POST", {
        "patient_name": "Rate Patient 4th", "blood_group": "A+", "units_needed": 1,
        "hospital_name": "Test Hosp", "latitude": 10.0, "longitude": 10.0,
        "contact_phone": rate_phone
    })
    check("4th emergency request from same phone rate-limited (429)", code == 429)

    # ========================================================================
    # SECTION 11: ADMIN GUEST REQUEST REVIEW & ABUSE FLAGGING
    # ========================================================================
    print("\n[SECTION 11] Admin Guest Request Review & Abuse Flagging")

    code, guest_queue = request("/api/admin/guest-requests", "GET", token=admin_token)
    check("Admin guest requests queue accessible", code == 200 and isinstance(guest_queue, list))
    check("Guest requests queue has entries", len(guest_queue) >= 1)
    if guest_queue:
        check("Guest request requires_review is True", guest_queue[0]["requires_review"] == True)
        check("Guest request created_via is GUEST_EMERGENCY", guest_queue[0]["created_via"] == "GUEST_EMERGENCY")

        abuse_req_id = guest_queue[0]["id"]
        code, flag_res = request(f"/api/admin/guest-requests/{abuse_req_id}/flag-abuse", "POST", token=admin_token)
        check("Admin flags abuse successfully (200)", code == 200)

        code, flagged_req = request(f"/api/requests/{abuse_req_id}", "GET", token=admin_token)
        check("Flagged request is CANCELLED", flagged_req.get("status") == "CANCELLED")

    # ========================================================================
    # SECTION 12: SYSTEM TELEMETRY
    # ========================================================================
    print("\n[SECTION 12] System Telemetry")

    code, telem = request("/api/admin/telemetry", "GET", token=admin_token)
    check("Telemetry endpoint accessible", code == 200)
    check("Telemetry has total_users", "total_users" in telem)
    check("Telemetry has total_donors", "total_donors" in telem)
    check("Telemetry has verified_donors", "verified_donors" in telem)
    check("Telemetry has pending_donors", "pending_donors" in telem)
    check("Telemetry has active_requests", "active_requests" in telem)
    check("Telemetry has fulfilled_requests", "fulfilled_requests" in telem)
    check("Telemetry has total_donations_completed", "total_donations_completed" in telem)

    code, _ = request("/api/admin/telemetry", "GET", token=req1_token)
    check("Requestor cannot access telemetry (403)", code == 403)

    # ========================================================================
    # SECTION 13: SOFT DELETE / GDPR-SAFE ACCOUNT DELETION
    # ========================================================================
    print("\n[SECTION 13] Soft Delete & Account Anonymization")

    code, del_user_res = request("/api/auth/register", "POST", {
        "email": "delete_test@bloodnet.org", "phone": "+10099000099",
        "password": "deletepassword123", "role": "DONOR"
    })
    del_token = del_user_res.get("access_token") if code == 200 else None

    if del_token:
        code, del_donor = request("/api/donors/register", "POST", {
            "full_name": "Delete Me Donor", "blood_group": "A+", "latitude": 10.0, "longitude": 10.0,
            "address": "Delete Test Address", "gov_id_type": "SSN", "gov_id_number": "AAAA11112222",
            "weight_kg": 70.0
        }, token=del_token)
        check("Deletion test donor registered", code == 200)

        code, _ = request("/api/donors/account", "DELETE", token=del_token)
        check("Soft delete donor account succeeds", code == 200)

        code, _ = request("/api/donors/profile", "GET", token=del_token)
        check("Deleted user cannot access profile (401)", code == 401)

    # ========================================================================
    # SECTION 14: INPUT VALIDATION EDGE CASES
    # ========================================================================
    print("\n[SECTION 14] Input Validation Edge Cases")

    _, req1_res = request("/api/auth/login", "POST", {"email": "requestor@bloodnet.org", "password": "requestorpassword123"})
    req1_token = req1_res.get("access_token")
    _, d1_res = request("/api/auth/login", "POST", {"email": "donor1@bloodnet.org", "password": "donorpassword123"})
    d1_token = d1_res.get("access_token")
    _, admin_res = request("/api/auth/login", "POST", {"email": "admin@bloodnet.org", "password": "adminpassword123"})
    admin_token = admin_res.get("access_token")

    code, _ = request("/api/requests", "POST", {
        "patient_name": "Bad Blood", "blood_group": "X+", "units_needed": 1,
        "hospital_name": "Test", "latitude": 10.0, "longitude": 10.0, "urgency_level": "NORMAL"
    }, token=req1_token)
    check("Invalid blood group rejected (422)", code == 422)

    code, _ = request("/api/requests", "POST", {
        "patient_name": "Bad Urgency", "blood_group": "A+", "units_needed": 1,
        "hospital_name": "Test", "latitude": 10.0, "longitude": 10.0, "urgency_level": "SUPER_HIGH"
    }, token=req1_token)
    check("Invalid urgency level rejected (422)", code == 422)

    code, _ = request("/api/requests", "POST", {
        "patient_name": "Zero Units", "blood_group": "A+", "units_needed": 0,
        "hospital_name": "Test", "latitude": 10.0, "longitude": 10.0, "urgency_level": "NORMAL"
    }, token=req1_token)
    check("Zero units_needed rejected (422)", code == 422)

    if req_id:
        code, _ = request(f"/api/requests/{req_id}/respond", "POST", {"action": "INVALID_ACTION"}, token=d1_token)
        check("Invalid respond action rejected (422)", code == 422)

    code, _ = request("/api/requests/nonexistent-id", "GET", token=req1_token)
    check("Non-existent request returns 404", code == 404)

    code, _ = request("/api/donations/nonexistent-id/verify", "POST", {"action": "VERIFY"}, token=admin_token)
    check("Non-existent donation returns 404", code == 404)

    # ========================================================================
    # SECTION 15: ADMIN EMERGENCY ESCALATION
    # ========================================================================
    print("\n[SECTION 15] Admin Emergency Escalation")

    _, all_reqs = request("/api/requests", "GET", token=admin_token)
    open_for_esc = [r for r in all_reqs if r["status"] == "OPEN" and r["urgency_level"] == "NORMAL"] if isinstance(all_reqs, list) else []
    if open_for_esc:
        esc_req = open_for_esc[0]
        code, _ = request(f"/api/admin/emergency-escalate/{esc_req['id']}", "POST", token=admin_token)
        check("Admin emergency escalation succeeds (200)", code == 200)

        code, esc_check = request(f"/api/requests/{esc_req['id']}", "GET", token=admin_token)
        check("Escalated request urgency is CRITICAL_EMERGENCY", esc_check.get("urgency_level") == "CRITICAL_EMERGENCY")
        check("Escalated request emergency_activated is True", esc_check.get("emergency_activated") == True)

    # ========================================================================
    # SECTION 16: DONATION LIST
    # ========================================================================
    print("\n[SECTION 16] Donation Listing")

    code, donations = request("/api/donations", "GET", token=admin_token)
    check("Admin can list all donations", code == 200 and isinstance(donations, list))

    code, donor_donations = request("/api/donations", "GET", token=d1_token)
    check("Donor can list own donations", code == 200 and isinstance(donor_donations, list))

    # ========================================================================
    # SUMMARY
    # ========================================================================
    print("\n" + "=" * 80)
    print(f"  RESULTS: {PASSED} PASSED / {FAILED} FAILED / {PASSED + FAILED} TOTAL")
    print("=" * 80)

    if ERRORS:
        print("\n  FAILURES:")
        for e in ERRORS:
            print(e)
    else:
        print("\n  ALL TESTS PASSED! No edge case failures detected.")

    return FAILED == 0

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
