import urllib.request
import json

BASE_URL = "http://localhost:8000"

def request(path, method="GET", data=None, token=None):
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw_body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw_body)
        except Exception:
            return e.code, {"raw_error": raw_body}

def main():
    print("--- 1. Health Check ---")
    code, res = request("/health")
    print(f"Health ({code}):", res)

    print("\n--- 2. Login Admin & Requestor ---")
    code, admin_res = request("/api/auth/login", "POST", {"email": "admin@bloodnet.org", "password": "adminpassword123"})
    admin_token = admin_res.get("access_token")
    code, req_res = request("/api/auth/login", "POST", {"email": "requestor@bloodnet.org", "password": "requestorpassword123"})
    req_token = req_res.get("access_token")

    print("\n--- 3. Login Donor 1 ---")
    code, d1_res = request("/api/auth/login", "POST", {"email": "donor1@bloodnet.org", "password": "donorpassword123"})
    d1_token = d1_res.get("access_token")

    print("\n--- 4. Get Blood Requests & Broadcast Alert ---")
    code, requests_list = request("/api/requests", "GET", token=req_token)
    if isinstance(requests_list, list) and len(requests_list) > 0:
        req_id = requests_list[0]["id"]
        print(f"Broadcasting request {req_id}...")
        code, bc_res = request(f"/api/requests/{req_id}/broadcast", "POST", {"radius_km": 10.0}, token=req_token)
        print("Broadcast Output:", bc_res)

        print(f"\n--- 5. Feature 1: GET /api/requests/{req_id}/broadcasts ---")
        code, req_broadcasts = request(f"/api/requests/{req_id}/broadcasts", "GET", token=req_token)
        print(f"Broadcast Audit Trail Count ({code}):", len(req_broadcasts) if isinstance(req_broadcasts, list) else req_broadcasts)

        print(f"\n--- 6. Feature 2: GET /api/donors/me/notifications ---")
        code, d1_notifications = request("/api/donors/me/notifications", "GET", token=d1_token)
        print(f"Donor 1 Notifications Inbox Count ({code}):", len(d1_notifications) if isinstance(d1_notifications, list) else d1_notifications)

        print(f"\n--- 7. Donor Responds SEEN then ACCEPTED ---")
        code, seen_res = request(f"/api/requests/{req_id}/respond", "POST", {"action": "SEEN"}, token=d1_token)
        print("Mark SEEN Output:", seen_res)

        code, accept_res = request(f"/api/requests/{req_id}/respond", "POST", {"action": "ACCEPTED"}, token=d1_token)
        print("Accept Output:", accept_res)

        print(f"\n--- 8. Verify Updated Broadcast Status on Requestor Side ---")
        code, updated_broadcasts = request(f"/api/requests/{req_id}/broadcasts", "GET", token=req_token)
        if isinstance(updated_broadcasts, list):
            for b in updated_broadcasts:
                print(f"  - Donor: {b['donor_name']} | Updated Status: {b['status']} | RespondedAt: {b['responded_at']}")

    print("\n--- 9. PART B: EMERGENCY FAST-PATH (NO SIGNUP) ---")
    emerg_payload = {
        "patient_name": "Emergency Guest Patient",
        "blood_group": "B+",
        "units_needed": 2,
        "hospital_name": "Metro City Emergency Center",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "contact_phone": "+15550009999"
    }
    code, init_res = request("/api/emergency/request/init", "POST", emerg_payload)
    print(f"Emergency Init ({code}):", init_res)

    if code == 200:
        draft_id = init_res["request_draft_id"]
        otp_code = init_res["dev_otp"]

        code, verify_res = request("/api/emergency/request/verify", "POST", {"request_draft_id": draft_id, "otp": otp_code})
        print(f"Emergency Verify ({code}):", verify_res)

    print(f"\n--- 10. PART B: Admin Guest Requests Review Queue ---")
    code, guest_queue = request("/api/admin/guest-requests", "GET", token=admin_token)
    print(f"Admin Guest Requests Queue Count ({code}):", len(guest_queue) if isinstance(guest_queue, list) else guest_queue)
    if isinstance(guest_queue, list):
        for gr in guest_queue:
            print(f"  - Guest Request: {gr['patient_name']} | Blood: {gr['blood_group']} | ReviewRequired: {gr['requires_review']} | Via: {gr['created_via']}")

    print("\n--- 11. System Telemetry ---")
    code, telem = request("/api/admin/telemetry", "GET", token=admin_token)
    print("Telemetry:", telem)

if __name__ == "__main__":
    main()
