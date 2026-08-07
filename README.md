# 🩸 Lifeline Emergency Blood Donor Network System

An enterprise-grade, high-availability emergency blood donation platform built with **FastAPI**, **SQLAlchemy (Async)**, **Socket.IO**, and **React**. Lifeline connects blood requestors, emergency centers, verified donors, and system administrators using real-time spatial calculations, automated cooldown safety checks,Fernet-encrypted identity verification, and live notification streams.

---

## 🚀 Key Architectural Features & Specifications

### 1. 📍 Location Capture, Nominatim Geocoding & Pure Haversine Search
- **Browser Geolocation API Integration**: The web frontend features a `📍 Use My Current Location` control that captures browser GPS coordinates (`latitude`, `longitude`) with immediate visual feedback.
- **Server-Side OpenStreetMap Nominatim Geocoding**: If coordinates are omitted (`0.0, 0.0`), typed street addresses or hospital names are automatically geocoded server-side via OpenStreetMap Nominatim using custom `User-Agent: LifelineBloodDonorNetwork/1.0`. Unresolvable locations return an HTTP `400 Bad Request`.
- **Pure Distance Density Endpoint**: `GET /api/admin/donors/nearby?lat=&lng=&radius_km=` allows administrators to inspect surrounding donor density ranked purely by Haversine distance, explicitly bypassing blood-type compatibility and 90-day cooldown filters.

### 2. ⏳ Hard 90-Day Donor Cooldown Enforcement (Defense-in-Depth)
- **Centralized Cooldown Helper**: `is_donor_eligible_by_cooldown(donor)` calculates eligibility based on `last_donation_date + 90 days <= now_utc`.
- **Defense-in-Depth Enforcement**:
  - **Broadcast Matching**: Cooldown donors are excluded from candidate selection (`find_matching_donors`).
  - **Donor Profile**: Returns `next_eligible_date` to display cooldown status.
  - **Slot Reservation (`POST /api/requests/{id}/respond`)**: Re-evaluated inside an atomic locked transaction at accept time. Returns HTTP `400 Bad Request` if donor is in cooldown.
  - **Donation Verification (`POST /api/donations/{id}/verify`)**: Final safety net check before incrementing fulfilled unit counts.
  - **Client-Side Disable**: Accept button is disabled on the donor portal with clear date tooltips when a donor is in cooldown.

### 3. 🚨 "Blood Needed By" Medical Deadline & Dynamic Escalation
- **Request Creation Date Picker**: Requestors specify `blood_needed_by` (medical deadline).
- **Proximity Score Bonus**: Priority calculation grants up to **+30 bonus points** if the medical deadline is within 2 hours (`priority_score`).
- **30-Minute Automatic Escalation**: Background scheduler (`sweep_overstaying_requests`) scans open requests every 60s and automatically escalates requests to `CRITICAL_EMERGENCY` when `blood_needed_by` is within 30 minutes.
- **UI Warning Flags**: Overdue requests render prominent visual badges (`⚠️ Overdue`).

### 4. 📡 Live Socket.IO Broadcast Audit Trail & Donor Inbox
- **Requestor Audit Trail**: `GET /api/requests/{id}/broadcasts` yields real-time logs (`SENT`, `SEEN`, `ACCEPTED_PENDING_DONATION`, `DECLINED`, `NO_SHOW`, `SLOT_FILLED`) joined with donor details.
- **Live Socket Sync**: `donor_response_updated` events update broadcast logs in-place without page refresh.
- **Persisted Donor Inbox**: `GET /api/donors/me/notifications` returns all notifications targeted to the donor with live push updates.

### 5. 🔒 Exact Unit Fulfillment §4 & Concurrency Control
- **Atomic Slot Lock**: `POST /api/requests/{id}/respond` uses `SELECT FOR UPDATE` database row locking to reserve slots at accept time.
- **Strict Over-Fulfillment Protection**: `POST /api/donations/{id}/verify` verifies that `units_fulfilled + units_donated <= units_needed` inside an isolated transaction.

### 6. 📱 Emergency Fast-Path (Guest OTP Dispatch)
- **Zero-Signup Dispatch**: Emergency users submit patient details and receive a 6-digit SMS OTP.
- **Instant 25km Radius Broadcast**: Upon OTP verification (`POST /api/emergency/request/verify`), a guest account is created and an emergency broadcast is dispatched immediately.
- **Abuse Prevention**: Rate-limited to 3 requests per phone number and requires administrative review (`created_via='GUEST_EMERGENCY'`).

---

## 🛠️ Technology Stack

- **Backend**: Python 3.10+, FastAPI, Uvicorn, SQLAlchemy 2.0 (AsyncIO), AsyncPG / SQLite, APScheduler, Socket.IO (`python-socketio`), Cryptography (Fernet AES-128).
- **Frontend**: React 18, Vite, Tailwind CSS / Vanilla CSS, Socket.IO Client, HTML5 Geolocation API.
- **Database**: SQLite / PostgreSQL with Spatial Indexing & Transactions.

---

## 📂 Project Structure

```
KeyHack/
├── backend/
│   ├── app/
│   │   ├── api/                  # REST API Route Handlers
│   │   │   ├── admin.py          # Admin management & pure nearby search (§1.4)
│   │   │   ├── auth.py           # Registration & JWT Authentication
│   │   │   ├── donations.py      # Donation check-in & verification
│   │   │   ├── donors.py         # Donor profiles & notification inbox
│   │   │   ├── emergency.py      # Guest emergency fast-path & SMS OTP
│   │   │   └── requests.py       # Request creation, matching & broadcast logs
│   │   ├── core/                 # Config, Database, Security, Fernet Encryption
│   │   ├── models/               # SQLAlchemy Async ORM Data Models
│   │   │   ├── blood_request.py  # BloodRequest model (blood_needed_by)
│   │   │   ├── broadcast_log.py  # BroadcastLog audit records
│   │   │   ├── donation.py       # Donation check-in & verification records
│   │   │   ├── donor.py          # Donor profile model
│   │   │   └── user.py           # User authentication model
│   │   ├── schemas/              # Pydantic Schemas & DTOs
│   │   └── services/             # Business Logic & Algorithms
│   │       ├── geocoding.py      # Nominatim OpenStreetMap sync geocoder
│   │       ├── matching.py       # Haversine distance, priority score & 90d cooldown
│   │       ├── notifications.py # Socket.IO notification provider
│   │       └── scheduler.py      # APScheduler background overstay & deadline sweep
│   ├── main.py                   # FastAPI Application Entrypoint & Socket.IO Mounting
│   ├── seed.py                   # Seed Script for Realistic Edge Cases
│   └── test_comprehensive.py     # 116-Point Automated Test Suite
└── frontend/
    ├── src/
    │   ├── App.jsx               # React SPA Portal (Donor, Requestor, Admin, Fast-Path)
    │   └── main.jsx              # React Entrypoint
    ├── index.html
    └── package.json
```

---

## ⚙️ Installation & Local Setup

### 1. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install fastapi uvicorn sqlalchemy aiosqlite pydantic python-socketio cryptography requests apscheduler passlib python-jose

# Seed database with realistic edge-case dataset
python seed.py

# Start FastAPI Uvicorn Server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The backend server will run at `http://localhost:8000`. Documentation will be available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 2. Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install node dependencies
npm install

# Start Vite Development Server
npm run dev
```

The web application will run at `http://localhost:5173`.

---

## 🔑 Demo & Test Accounts (`seed.py`)

The seed script creates pre-configured accounts covering all edge cases:

| Role | Email | Password | Details & Coverage |
| :--- | :--- | :--- | :--- |
| **ADMIN** | `admin@bloodnet.org` | `adminpassword123` | Full Console access, ID verification, telemetry |
| **REQUESTOR** | `requestor@bloodnet.org` | `requestorpassword123` | Metro City General Hospital requestor |
| **REQUESTOR** | `stjude@bloodnet.org` | `requestorpassword123` | St. Jude Children's Hospital requestor |
| **GUEST** | `guest_emerg_1@bloodnet.org` | `guestpass123` | Guest Emergency Fast-Path User |
| **DONOR 1** | `donor1@bloodnet.org` | `donorpassword123` | **B+ Verified & Available** (1.1km away) |
| **DONOR 2** | `donor2@bloodnet.org` | `donorpassword123` | **O- Universal Donor** (Eligible for all groups) |
| **DONOR 3** | `donor3@bloodnet.org` | `donorpassword123` | **40d Cooldown** (Excluded by 90d rule) |
| **DONOR 4** | `donor4@bloodnet.org` | `donorpassword123` | **Pending Admin Review** (Unverified) |
| **DONOR 5** | `donor5@bloodnet.org` | `donorpassword123` | **Marked Unavailable** (Toggled Off) |
| **DONOR 6** | `donor6@bloodnet.org` | `donorpassword123` | **Broadcast Cooldown** (Broadcasted 2h ago) |
| **DONOR 9** | `donor9@bloodnet.org` | `donorpassword123` | **85d Cooldown Boundary** (Excluded) |
| **DONOR 10** | `donor10@bloodnet.org` | `donorpassword123` | **91d Cooldown Boundary** (Eligible) |

---

## 📑 Core REST API Endpoint Reference

### Authentication & Profiles (`/api/auth`, `/api/donors`)
- `POST /api/auth/register` — Register user account (`DONOR`, `REQUESTOR`).
- `POST /api/auth/login` — Authenticate and receive JWT Bearer token.
- `GET /api/auth/me` — Fetch current user identity & role.
- `POST /api/donors/register` — Register donor profile (Geocodes address if lat/lng are 0).
- `GET /api/donors/profile` — Fetch donor profile with masked Gov ID & `next_eligible_date`.
- `GET /api/donors/me/notifications` — Fetch persisted donor broadcast notifications.
- `PUT /api/donors/availability` — Toggle donor availability state.

### Requests & Matching (`/api/requests`)
- `POST /api/requests` — Create blood request (`blood_needed_by`, geocoding fallback).
- `GET /api/requests` — List blood requests with optional `status_filter`.
- `GET /api/requests/{id}/matches` — Rank matching donors using Haversine & priority scores.
- `POST /api/requests/{id}/broadcast` — Dispatch broadcast notifications within radius.
- `GET /api/requests/{id}/broadcasts` — Requestor broadcast audit trail joined with donor info.
- `POST /api/requests/{id}/respond` — Respond to broadcast (`SEEN`, `DECLINED`, `ACCEPTED`).
- `PATCH /api/requests/{id}/cancel` — Withdraw/cancel blood request.

### Emergency Fast-Path (`/api/emergency`)
- `POST /api/emergency/request/init` — Initiate guest request & issue SMS OTP.
- `POST /api/emergency/request/verify` — Verify OTP, register guest, & dispatch 25km alert.

### Admin Console (`/api/admin`)
- `GET /api/admin/pending-donors` — List pending donor profiles with decrypted Gov IDs.
- `POST /api/admin/verify-donor/{id}` — Approve or reject donor registration.
- `GET /api/admin/donors/nearby` — **Pure distance Haversine nearby donor density search** (§1.4).
- `GET /api/admin/guest-requests` — Review emergency guest requests.
- `POST /api/admin/guest-requests/{id}/flag-abuse` — Flag guest abuse & cancel request.
- `POST /api/admin/emergency-escalate/{id}` — Manually escalate request to `CRITICAL_EMERGENCY`.
- `GET /api/admin/telemetry` — System operational stats & counters.

---

## 🧪 Testing & Automated Verification

Run the comprehensive 116-point automated test suite:

```bash
# Ensure server is running on localhost:8000
python test_comprehensive.py
```

The test suite validates:
1. System infrastructure & health checks.
2. Authentication, role-based authorization, and invalid credential rejections.
3. Donor profile registration, geocoding fallback, and Fernet ID encryption.
4. Administrative verification workflows.
5. Spatial Haversine distance calculations and priority scoring.
6. 90-day donor cooldown enforcement across all execution layers.
7. Real-time broadcast logs and audit trails.
8. Atomic unit fulfillment row locks (`SELECT FOR UPDATE`).
9. Emergency Fast-Path OTP verification and rate-limiting.
10. System telemetry and account soft-deletion.

---

## 📜 License

Distributed under the MIT License. See `LICENSE` for details.
