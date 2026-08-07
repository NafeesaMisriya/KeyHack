const { useState, useEffect, createContext, useContext } = React;

// API Service Client
const API_BASE = '/api';

const getHeaders = () => {
  const token = localStorage.getItem('bloodnet_token');
  const headers = { 'Content-Type': 'application/json' };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
};

const handleResponse = async (response) => {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const errorMsg = data.detail || data.message || `HTTP Error ${response.status}`;
    throw new Error(typeof errorMsg === 'string' ? errorMsg : JSON.stringify(errorMsg));
  }
  return data;
};

const api = {
  register: async (userData) => {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(userData),
    });
    return handleResponse(res);
  },
  login: async (credentials) => {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(credentials),
    });
    return handleResponse(res);
  },
  getMe: async () => {
    const res = await fetch(`${API_BASE}/auth/me`, { headers: getHeaders() });
    return handleResponse(res);
  },
  registerDonor: async (donorData) => {
    const res = await fetch(`${API_BASE}/donors/register`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(donorData),
    });
    return handleResponse(res);
  },
  getDonorProfile: async () => {
    const res = await fetch(`${API_BASE}/donors/profile`, { headers: getHeaders() });
    return handleResponse(res);
  },
  getDonorNotifications: async () => {
    const res = await fetch(`${API_BASE}/donors/me/notifications`, { headers: getHeaders() });
    return handleResponse(res);
  },
  updateAvailability: async (is_available) => {
    const res = await fetch(`${API_BASE}/donors/availability`, {
      method: 'PUT',
      headers: getHeaders(),
      body: JSON.stringify({ is_available }),
    });
    return handleResponse(res);
  },
  getRequests: async (statusFilter = '') => {
    const url = statusFilter ? `${API_BASE}/requests?status_filter=${statusFilter}` : `${API_BASE}/requests`;
    const res = await fetch(url, { headers: getHeaders() });
    return handleResponse(res);
  },
  createRequest: async (reqData) => {
    const res = await fetch(`${API_BASE}/requests`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(reqData),
    });
    return handleResponse(res);
  },
  getMatches: async (requestId, radiusKm = 50.0) => {
    const res = await fetch(`${API_BASE}/requests/${requestId}/matches?radius_km=${radiusKm}`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },
  getRequestBroadcasts: async (requestId) => {
    const res = await fetch(`${API_BASE}/requests/${requestId}/broadcasts`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },
  broadcastRequest: async (requestId, radiusKm = 10.0) => {
    const res = await fetch(`${API_BASE}/requests/${requestId}/broadcast`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ radius_km: radiusKm }),
    });
    return handleResponse(res);
  },
  respondToBroadcast: async (requestId, action) => {
    const res = await fetch(`${API_BASE}/requests/${requestId}/respond`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ action }),
    });
    return handleResponse(res);
  },
  cancelRequest: async (requestId) => {
    const res = await fetch(`${API_BASE}/requests/${requestId}/cancel`, {
      method: 'PATCH',
      headers: getHeaders(),
    });
    return handleResponse(res);
  },
  initEmergencyRequest: async (emergencyData) => {
    const res = await fetch(`${API_BASE}/emergency/request/init`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(emergencyData),
    });
    return handleResponse(res);
  },
  verifyEmergencyRequest: async (verifyData) => {
    const res = await fetch(`${API_BASE}/emergency/request/verify`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(verifyData),
    });
    return handleResponse(res);
  },
  getGuestRequests: async () => {
    const res = await fetch(`${API_BASE}/admin/guest-requests`, { headers: getHeaders() });
    return handleResponse(res);
  },
  flagGuestAbuse: async (requestId) => {
    const res = await fetch(`${API_BASE}/admin/guest-requests/${requestId}/flag-abuse`, {
      method: 'POST',
      headers: getHeaders(),
    });
    return handleResponse(res);
  },
  getPendingDonors: async () => {
    const res = await fetch(`${API_BASE}/admin/pending-donors`, { headers: getHeaders() });
    return handleResponse(res);
  },
  verifyDonorAction: async (donorId, action, rejectionReason = '') => {
    const res = await fetch(`${API_BASE}/admin/verify-donor/${donorId}`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ action, rejection_reason: rejectionReason }),
    });
    return handleResponse(res);
  },
  emergencyEscalate: async (requestId) => {
    const res = await fetch(`${API_BASE}/admin/emergency-escalate/${requestId}`, {
      method: 'POST',
      headers: getHeaders(),
    });
    return handleResponse(res);
  },
  getTelemetry: async () => {
    const res = await fetch(`${API_BASE}/admin/telemetry`, { headers: getHeaders() });
    return handleResponse(res);
  },
  getAdminRequests: async (statusFilter = '', emergencyActivated = null, page = 1) => {
    let url = `${API_BASE}/admin/requests?page=${page}`;
    if (statusFilter) url += `&status=${statusFilter}`;
    if (emergencyActivated !== null) url += `&emergency_activated=${emergencyActivated}`;
    const res = await fetch(url, { headers: getHeaders() });
    return handleResponse(res);
  },
  getAdminBroadcasts: async (page = 1) => {
    const res = await fetch(`${API_BASE}/admin/broadcasts?page=${page}`, { headers: getHeaders() });
    return handleResponse(res);
  },
  getAdminDonations: async (statusFilter = '', page = 1) => {
    let url = `${API_BASE}/admin/donations?page=${page}`;
    if (statusFilter) url += `&status=${statusFilter}`;
    const res = await fetch(url, { headers: getHeaders() });
    return handleResponse(res);
  },
  getAdminNearbyDonors: async (lat, lng, radiusKm = 50.0) => {
    const res = await fetch(`${API_BASE}/admin/donors/nearby?lat=${lat}&lng=${lng}&radius_km=${radiusKm}`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },
  verifyDonation: async (donationId, action = 'VERIFY') => {
    const res = await fetch(`${API_BASE}/donations/${donationId}/verify`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ action }),
    });
    return handleResponse(res);
  },
};

// Contexts
const AuthContext = createContext(null);
const SocketContext = createContext(null);

// Device & Manual Location Picker Component
function LocationPicker({ lat, lng, address, onLocationChange }) {
  const [mode, setMode] = useState('live'); // 'live' | 'manual'
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [geoStatus, setGeoStatus] = useState('');
  const [manualAddress, setManualAddress] = useState(address || '');
  const [manualLat, setManualLat] = useState(lat || 0.0);
  const [manualLng, setManualLng] = useState(lng || 0.0);

  useEffect(() => {
    setManualAddress(address || '');
    if (lat) setManualLat(lat);
    if (lng) setManualLng(lng);
  }, [address, lat, lng]);

  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError('Geolocation API is not supported by your browser. Please enter your location manually below.');
      setMode('manual');
      return;
    }

    setLoading(true);
    setError('');
    setGeoStatus('Acquiring live device GPS coordinates...');

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const latitude = parseFloat(position.coords.latitude.toFixed(4));
        const longitude = parseFloat(position.coords.longitude.toFixed(4));
        onLocationChange({ latitude, longitude });
        setManualLat(latitude);
        setManualLng(longitude);
        setGeoStatus(`📍 Live GPS Captured: ${latitude}, ${longitude}`);
        setLoading(false);
      },
      (err) => {
        console.warn('Geolocation permission denied or failed:', err);
        setError('Live location permission denied or unavailable. Switch to Manual Location below to enter street address or custom coordinates.');
        setGeoStatus('');
        setLoading(false);
        setMode('manual');
      },
      { timeout: 10000, enableHighAccuracy: true }
    );
  };

  const handleApplyManualLocation = () => {
    const resolvedAddress = manualAddress.trim();
    const latitude = parseFloat(manualLat) || 0.0;
    const longitude = parseFloat(manualLng) || 0.0;

    if (!resolvedAddress && latitude === 0.0 && longitude === 0.0) {
      setError('Please enter a manual street address or latitude/longitude coordinates.');
      return;
    }

    setError('');
    if (latitude !== 0.0 || longitude !== 0.0) {
      setGeoStatus(`📍 Manual Coordinates Set: ${latitude}, ${longitude}`);
    } else {
      setGeoStatus(`📍 Manual Location Set: ${resolvedAddress} (Nominatim geocoding active)`);
    }

    onLocationChange({ latitude, longitude, address: resolvedAddress });
  };

  return (
    <div className="space-y-3 rounded-2xl border border-gray-800 bg-dark-950/80 p-3.5">
      <div className="flex items-center justify-between">
        <label className="block text-xs font-bold text-gray-200">Location Selection Option</label>
        <div className="flex space-x-1.5 p-1 bg-dark-900 rounded-xl border border-gray-800 text-[11px]">
          <button
            type="button"
            onClick={() => { setMode('live'); handleUseCurrentLocation(); }}
            className={`px-2.5 py-1 rounded-lg font-bold transition ${
              mode === 'live'
                ? 'bg-sky-600 text-white shadow'
                : 'text-gray-400 hover:text-white'
            }`}
          >
            📍 Live GPS
          </button>
          <button
            type="button"
            onClick={() => setMode('manual')}
            className={`px-2.5 py-1 rounded-lg font-bold transition ${
              mode === 'manual'
                ? 'bg-blood-600 text-white shadow'
                : 'text-gray-400 hover:text-white'
            }`}
          >
            ✏️ Manual Location
          </button>
        </div>
      </div>

      {mode === 'live' ? (
        <div className="space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="text-gray-400">Capturing live browser position...</span>
            <button
              type="button"
              onClick={handleUseCurrentLocation}
              disabled={loading}
              className="px-3 py-1 rounded-lg text-[11px] font-bold bg-sky-600/20 text-sky-400 hover:bg-sky-600/30 border border-sky-500/40 transition"
            >
              {loading ? '⏳ Locating...' : '🔄 Refresh Live GPS'}
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-2.5 pt-1">
          <div>
            <label className="block text-[11px] font-semibold text-gray-400 mb-1">Manual Address / Landmark</label>
            <input
              type="text"
              value={manualAddress}
              onChange={(e) => setManualAddress(e.target.value)}
              placeholder="e.g. Medical Trust Hospital, MG Road, Kochi"
              className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-blood-500"
            />
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <div>
              <label className="block text-[10px] font-semibold text-gray-400 mb-1">Custom Latitude (Optional)</label>
              <input
                type="number"
                step="0.0001"
                value={manualLat}
                onChange={(e) => setManualLat(parseFloat(e.target.value) || 0.0)}
                placeholder="e.g. 9.9645"
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-2.5 py-1.5 text-xs text-white font-mono"
              />
            </div>
            <div>
              <label className="block text-[10px] font-semibold text-gray-400 mb-1">Custom Longitude (Optional)</label>
              <input
                type="number"
                step="0.0001"
                value={manualLng}
                onChange={(e) => setManualLng(parseFloat(e.target.value) || 0.0)}
                placeholder="e.g. 76.2860"
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-2.5 py-1.5 text-xs text-white font-mono"
              />
            </div>
          </div>

          <button
            type="button"
            onClick={handleApplyManualLocation}
            className="w-full py-2 bg-blood-600 hover:bg-blood-700 text-white font-bold text-xs rounded-xl shadow transition"
          >
            ✓ Apply Manual Location
          </button>
        </div>
      )}

      {geoStatus && (
        <div className="p-2 bg-emerald-950/60 border border-emerald-600/40 text-emerald-300 text-[11px] rounded-lg font-mono flex items-center justify-between">
          <span>{geoStatus}</span>
          <span className="text-[10px] bg-emerald-900 px-1.5 py-0.5 rounded text-emerald-200">Confirmed</span>
        </div>
      )}

      {error && (
        <div className="p-2 bg-amber-950/60 border border-amber-600/40 text-amber-300 text-[11px] rounded-lg">
          {error}
        </div>
      )}
    </div>
  );
}

// Status Badge Component
function StatusBadge({ status }) {
  const statusMap = {
    SENT: { bg: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30', label: 'Broadcast Sent', icon: '📡' },
    SEEN: { bg: 'bg-amber-500/10 text-amber-400 border-amber-500/30', label: 'Notification Seen', icon: '👀' },
    ACCEPTED_PENDING_DONATION: { bg: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40 font-bold', label: 'Slot Reserved', icon: '⏳' },
    ACCEPTED: { bg: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40 font-bold', label: 'Slot Reserved', icon: '⏳' },
    COMPLETED: { bg: 'bg-emerald-600/30 text-emerald-400 border-emerald-500/50 font-black', label: 'Donated & Verified', icon: '✅' },
    VERIFIED: { bg: 'bg-emerald-600/30 text-emerald-400 border-emerald-500/50 font-black', label: 'Verified', icon: '✅' },
    DECLINED: { bg: 'bg-rose-500/10 text-rose-400 border-rose-500/30', label: 'Declined', icon: '✕' },
    NO_SHOW: { bg: 'bg-purple-500/10 text-purple-400 border-purple-500/30', label: 'No-Show (Slot Released)', icon: '⚠️' },
    SLOT_FILLED: { bg: 'bg-zinc-500/10 text-zinc-400 border-zinc-500/30', label: 'Slots Filled', icon: '🔒' },
    EXPIRED: { bg: 'bg-gray-500/10 text-gray-400 border-gray-500/30', label: 'Expired', icon: '⌛' },
    OPEN: { bg: 'bg-sky-500/10 text-sky-400 border-sky-500/30', label: 'Open', icon: '🟢' },
    IN_PROGRESS: { bg: 'bg-amber-500/20 text-amber-300 border-amber-500/40 font-semibold', label: 'In Progress', icon: '🔄' },
    FULFILLED: { bg: 'bg-emerald-600/30 text-emerald-400 border-emerald-500/50 font-extrabold', label: 'Fulfilled', icon: '🎉' },
    CANCELLED: { bg: 'bg-rose-500/10 text-rose-400 border-rose-500/30', label: 'Cancelled', icon: '🚫' },
  };

  const item = statusMap[status] || { bg: 'bg-gray-500/10 text-gray-400 border-gray-500/30', label: status, icon: '•' };

  return (
    <span className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${item.bg}`}>
      <span>{item.icon}</span>
      <span>{item.label}</span>
    </span>
  );
}

// Multi-Segment Unit Fulfillment Progress Bar Component
function UnitProgressBar({ unitsNeeded, unitsCommitted = 0, unitsFulfilled = 0 }) {
  const total = Math.max(unitsNeeded, 1);
  const fulfilledPct = Math.min(100, (unitsFulfilled / total) * 100);
  const committedPct = Math.min(100 - fulfilledPct, (unitsCommitted / total) * 100);
  const remainingPct = Math.max(0, 100 - fulfilledPct - committedPct);

  return (
    <div className="space-y-1.5 w-full">
      <div className="flex justify-between text-xs">
        <span className="text-gray-400">Unit Fulfillment:</span>
        <span className="font-bold text-white font-mono">
          <span className="text-emerald-400">{unitsFulfilled} verified</span>
          {unitsCommitted > 0 && <span className="text-amber-400"> + {unitsCommitted} reserved</span>} / {unitsNeeded} needed
        </span>
      </div>
      <div className="h-2.5 w-full bg-dark-950 rounded-full overflow-hidden flex border border-gray-800">
        {fulfilledPct > 0 && (
          <div className="bg-emerald-500 h-full transition-all duration-500" style={{ width: `${fulfilledPct}%` }} title={`${unitsFulfilled} Verified`} />
        )}
        {committedPct > 0 && (
          <div className="bg-amber-400 h-full transition-all duration-500 bg-[linear-gradient(45deg,rgba(0,0,0,0.15)_25%,transparent_25%,transparent_50%,rgba(0,0,0,0.15)_50%,rgba(0,0,0,0.15)_75%,transparent_75%,transparent)] bg-[length:12px_12px]" style={{ width: `${committedPct}%` }} title={`${unitsCommitted} Slot Reserved`} />
        )}
        {remainingPct > 0 && (
          <div className="bg-gray-800 h-full" style={{ width: `${remainingPct}%` }} title="Remaining Needed" />
        )}
      </div>
    </div>
  );
}

// Countdown Timer Component for 90-Day Eligibility & Profile Cooldown Indicator
function CountdownTimer({ lastDonationDate, nextEligibleDate }) {
  if (nextEligibleDate) {
    const nextDate = new Date(nextEligibleDate);
    const now = new Date();
    if (nextDate > now) {
      const diffDays = Math.ceil((nextDate - now) / (1000 * 60 * 60 * 24));
      return (
        <div className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">
          <span>In Cooldown: Next Eligible in {diffDays} days ({nextDate.toLocaleDateString()})</span>
        </div>
      );
    }
  }

  return (
    <div className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
      <span>Eligible to Donate Now</span>
    </div>
  );
}

// Toast Alert Component
function ToastNotification({ toast, onClose }) {
  if (!toast) return null;
  return (
    <div className={`fixed bottom-6 right-6 z-50 p-4 rounded-xl shadow-2xl border flex items-center space-x-3 text-xs font-bold transition ${
      toast.type === 'error' ? 'bg-rose-950 text-rose-200 border-rose-600' : 'bg-emerald-950 text-emerald-200 border-emerald-600'
    }`}>
      <span>{toast.type === 'error' ? '❌' : '✅'}</span>
      <span>{toast.message}</span>
      <button onClick={onClose} className="ml-4 text-gray-400 hover:text-white">✕</button>
    </div>
  );
}

// Emergency Live Toast Notification Banner
function EmergencyBanner({ alerts, onDismiss }) {
  if (!alerts || alerts.length === 0) return null;

  return (
    <div className="fixed top-16 left-0 right-0 z-50 p-4 max-w-4xl mx-auto space-y-2 pointer-events-none">
      {alerts.map((alert, index) => (
        <div
          key={index}
          className="pointer-events-auto bg-blood-900/90 border border-blood-500 text-white p-4 rounded-xl shadow-2xl flex items-center justify-between glow-red animate-pulse"
        >
          <div className="flex items-center space-x-3">
            <span className="flex h-3 w-3 relative">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-3 w-3 bg-rose-500"></span>
            </span>
            <div>
              <h4 className="font-bold text-sm text-blood-100 uppercase tracking-wider">
                EMERGENCY ALERT: {alert.bloodGroup} Blood Needed ({alert.units || 1} Units)
              </h4>
              <p className="text-xs text-rose-200">
                Hospital: {alert.hospital || 'Metro City Hospital'} — {alert.reason || 'Urgent Broadcast'}
              </p>
            </div>
          </div>
          <button
            onClick={() => onDismiss(index)}
            className="text-xs bg-white/10 hover:bg-white/20 px-3 py-1 rounded-lg transition"
          >
            Dismiss
          </button>
        </div>
      ))}
    </div>
  );
}

// Main Navbar
function Navbar({ activeTab, setActiveTab, unreadCount, onOpenEmergency }) {
  const { user, logout } = useContext(AuthContext);

  return (
    <nav className="border-b border-gray-800 bg-dark-800/80 backdrop-blur-md sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center space-x-3 cursor-pointer" onClick={() => setActiveTab('landing')}>
            <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-blood-700 to-blood-500 flex items-center justify-center shadow-lg shadow-blood-900/50">
              <span className="text-xl font-black text-white">🩸</span>
            </div>
            <div>
              <span className="font-bold text-xl tracking-tight text-white font-heading">LIFELINE</span>
              <span className="text-xs block text-blood-500 font-semibold tracking-wider uppercase">Donor Network</span>
            </div>
          </div>

          <div className="flex items-center space-x-3">
            <button
              onClick={onOpenEmergency}
              className="px-3.5 py-2 rounded-xl text-xs font-black bg-rose-600 hover:bg-rose-700 text-white shadow-lg shadow-rose-900/50 animate-pulse border border-rose-400/30 flex items-center space-x-1.5"
            >
              <span>🚨</span>
              <span>Emergency — No Signup</span>
            </button>

            {user ? (
              <>
                {(user.role === 'DONOR' || user.role === 'ADMIN') && (
                  <button
                    onClick={() => setActiveTab('donor_dashboard')}
                    className={`px-4 py-2 rounded-xl text-sm font-medium transition relative ${
                      activeTab === 'donor_dashboard'
                        ? 'bg-blood-600 text-white shadow-lg shadow-blood-900/50'
                        : 'text-gray-300 hover:bg-dark-700'
                    }`}
                  >
                    <span>Donor</span>
                    {unreadCount > 0 && (
                      <span className="ml-2 inline-flex items-center justify-center px-2 py-0.5 text-xs font-bold leading-none text-white bg-rose-500 rounded-full">
                        {unreadCount}
                      </span>
                    )}
                  </button>
                )}

                {(user.role === 'REQUESTOR' || user.role === 'ADMIN') && (
                  <button
                    onClick={() => setActiveTab('requestor_dashboard')}
                    className={`px-4 py-2 rounded-xl text-sm font-medium transition ${
                      activeTab === 'requestor_dashboard'
                        ? 'bg-blood-600 text-white shadow-lg shadow-blood-900/50'
                        : 'text-gray-300 hover:bg-dark-700'
                    }`}
                  >
                    Requestor
                  </button>
                )}

                {user.role === 'ADMIN' && (
                  <button
                    onClick={() => setActiveTab('admin_dashboard')}
                    className={`px-4 py-2 rounded-xl text-sm font-bold tracking-wide transition ${
                      activeTab === 'admin_dashboard'
                        ? 'bg-amber-600 text-white shadow-lg shadow-amber-900/50'
                        : 'bg-amber-500/10 text-amber-400 hover:bg-amber-500/20'
                    }`}
                  >
                    Admin
                  </button>
                )}

                <div className="flex items-center space-x-3 pl-3 border-l border-gray-800">
                  <div className="text-right hidden sm:block">
                    <p className="text-xs font-semibold text-gray-200">{user.email}</p>
                    <span className="inline-block text-[10px] px-2 py-0.5 rounded bg-gray-800 text-blood-400 uppercase font-bold">
                      {user.role} {user.is_guest ? '(GUEST)' : ''}
                    </span>
                  </div>
                  <button
                    onClick={logout}
                    className="px-3 py-1.5 rounded-lg text-xs font-semibold text-gray-400 hover:text-white hover:bg-gray-800 transition"
                  >
                    Logout
                  </button>
                </div>
              </>
            ) : (
              <div className="flex items-center space-x-3">
                <button
                  onClick={() => setActiveTab('login')}
                  className="px-4 py-2 rounded-xl text-sm font-medium text-gray-300 hover:bg-dark-700 transition"
                >
                  Sign In
                </button>
                <button
                  onClick={() => setActiveTab('signup')}
                  className="px-4 py-2 rounded-xl text-sm font-semibold bg-blood-600 text-white hover:bg-blood-700 transition shadow-lg shadow-blood-900/50"
                >
                  Create Account
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}

// App Container
function App() {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('bloodnet_token'));
  const [activeTab, setActiveTab] = useState('landing');
  const [socket, setSocket] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [isEmergencyModalOpen, setIsEmergencyModalOpen] = useState(false);
  const [toast, setToast] = useState(null);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 4000);
  };

  // Initialize Auth
  useEffect(() => {
    if (token) {
      api.getMe()
        .then((userData) => {
          setUser(userData);
          if (userData.role === 'DONOR') setActiveTab('donor_dashboard');
          else if (userData.role === 'REQUESTOR') setActiveTab('requestor_dashboard');
          else if (userData.role === 'ADMIN') setActiveTab('admin_dashboard');
        })
        .catch(() => {
          localStorage.removeItem('bloodnet_token');
          setToken(null);
          setUser(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, [token]);

  // Fetch unread count for donor
  const updateUnreadBadge = async () => {
    if (user && (user.role === 'DONOR' || user.role === 'ADMIN')) {
      try {
        const notifs = await api.getDonorNotifications();
        const unread = notifs.filter((n) => n.status === 'SENT' || n.status === 'SEEN').length;
        setUnreadCount(unread);
      } catch (err) {
        // ignore if profile not created yet
      }
    }
  };

  useEffect(() => {
    updateUnreadBadge();
  }, [user, activeTab]);

  // Initialize Socket.IO connection
  useEffect(() => {
    if (typeof io === 'undefined') return;
    const socketInstance = io(window.location.origin, {
      path: '/socket.io',
      transports: ['websocket', 'polling'],
    });

    socketInstance.on('connect', () => {
      console.log('Socket Connected:', socketInstance.id);
      if (user) {
        socketInstance.emit('join_room', { userId: user.id, role: user.role });
      }
    });

    socketInstance.on('new_emergency_broadcast', (payload) => {
      console.log('Live Alert:', payload);
      setAlerts((prev) => [payload, ...prev]);
      updateUnreadBadge();
    });

    socketInstance.on('emergency_escalation_alert', (payload) => {
      console.log('Escalation Alert:', payload);
      setAlerts((prev) => [payload, ...prev]);
    });

    setSocket(socketInstance);

    return () => {
      socketInstance.disconnect();
    };
  }, [user]);

  const loginUser = (tokenStr, userData) => {
    localStorage.setItem('bloodnet_token', tokenStr);
    setToken(tokenStr);
    setUser(userData);
    showToast(`Welcome back, ${userData.email}`);
    if (userData.role === 'DONOR') setActiveTab('donor_dashboard');
    else if (userData.role === 'REQUESTOR') setActiveTab('requestor_dashboard');
    else if (userData.role === 'ADMIN') setActiveTab('admin_dashboard');
  };

  const logout = () => {
    localStorage.removeItem('bloodnet_token');
    setToken(null);
    setUser(null);
    setActiveTab('landing');
    setUnreadCount(0);
    showToast('Logged out successfully');
  };

  const dismissAlert = (index) => {
    setAlerts((prev) => prev.filter((_, i) => i !== index));
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-dark-900 flex items-center justify-center">
        <div className="text-center space-y-4">
          <div className="h-12 w-12 border-4 border-blood-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p className="text-gray-400 font-medium text-sm">Connecting to Lifeline Emergency Network...</p>
        </div>
      </div>
    );
  }

  return (
    <AuthContext.Provider value={{ user, loginUser, logout, showToast }}>
      <SocketContext.Provider value={{ socket }}>
        <div className="min-h-screen flex flex-col bg-dark-900 text-gray-100 font-sans">
          <Navbar activeTab={activeTab} setActiveTab={setActiveTab} unreadCount={unreadCount} onOpenEmergency={() => setIsEmergencyModalOpen(true)} />
          <EmergencyBanner alerts={alerts} onDismiss={dismissAlert} />
          <ToastNotification toast={toast} onClose={() => setToast(null)} />

          <main className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8">
            {activeTab === 'landing' && <LandingPage setActiveTab={setActiveTab} loginUser={loginUser} onOpenEmergency={() => setIsEmergencyModalOpen(true)} />}
            {activeTab === 'login' && <LoginPage loginUser={loginUser} setActiveTab={setActiveTab} />}
            {activeTab === 'signup' && <SignupPage loginUser={loginUser} setActiveTab={setActiveTab} />}
            {activeTab === 'donor_dashboard' && <DonorDashboardPage onUpdateUnread={updateUnreadBadge} />}
            {activeTab === 'requestor_dashboard' && <RequestorDashboardPage />}
            {activeTab === 'admin_dashboard' && <AdminDashboardPage />}
          </main>

          {isEmergencyModalOpen && (
            <EmergencyFastPathModal
              onClose={() => setIsEmergencyModalOpen(false)}
              onSuccess={(tokenStr, userData) => {
                setIsEmergencyModalOpen(false);
                loginUser(tokenStr, userData);
              }}
            />
          )}

          <footer className="border-t border-gray-800/60 bg-dark-950 py-8 text-center text-xs text-gray-500">
            <p>© 2026 Lifeline Emergency Blood Donor Network. High-Availability Operational System.</p>
          </footer>
        </div>
      </SocketContext.Provider>
    </AuthContext.Provider>
  );
}

// ------------------- EMERGENCY FAST-PATH MODAL -------------------
function EmergencyFastPathModal({ onClose, onSuccess }) {
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    patient_name: '',
    blood_group: 'B+',
    units_needed: 2,
    hospital_name: '',
    latitude: 0.0,
    longitude: 0.0,
    location_query: '',
    contact_phone: '',
    blood_needed_by: '',
  });
  const [draftId, setDraftId] = useState(null);
  const [otp, setOtp] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleInit = async (e) => {
    e.preventDefault();
    setError('');

    if (!formData.patient_name.trim()) return setError('Please enter patient name.');
    if (!formData.hospital_name.trim()) return setError('Please enter hospital name.');
    if (!/^\+?[0-9]{8,15}$/.test(formData.contact_phone.trim())) return setError('Please enter a valid phone number (8-15 digits, optional + prefix).');

    const payload = {
      ...formData,
      blood_needed_by: formData.blood_needed_by ? new Date(formData.blood_needed_by).toISOString() : null
    };

    setLoading(true);
    try {
      const res = await api.initEmergencyRequest(payload);
      setDraftId(res.request_draft_id);
      setStep(2);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async (e) => {
    e.preventDefault();
    setError('');

    if (!/^[0-9]{6}$/.test(otp.trim())) return setError('Please enter a valid 6-digit OTP code.');

    setLoading(true);
    try {
      const res = await api.verifyEmergencyRequest({ request_draft_id: draftId, otp: otp.trim() });
      onSuccess(res.access_token, res.user || { role: 'REQUESTOR', is_guest: True });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="glass-modal p-6 rounded-2xl max-w-lg w-full space-y-6 border border-rose-500/30">
        <div className="flex items-center justify-between border-b border-gray-800 pb-3">
          <div className="flex items-center space-x-2">
            <span className="text-xl">🚨</span>
            <h3 className="font-bold text-lg text-white">Emergency Fast-Path Dispatch</h3>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-white font-bold">✕</button>
        </div>

        {error && <div className="p-3 bg-rose-950/80 border border-rose-600/50 text-rose-200 text-xs rounded-xl font-semibold">{error}</div>}

        {step === 1 ? (
          <form onSubmit={handleInit} className="space-y-4 text-xs">
            <div>
              <label className="block text-gray-300 font-semibold mb-1">Patient Full Name</label>
              <input
                type="text"
                required
                value={formData.patient_name}
                onChange={(e) => setFormData({ ...formData, patient_name: e.target.value })}
                placeholder="e.g. John Miller"
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-gray-300 font-semibold mb-1">Blood Group Needed</label>
                <select
                  value={formData.blood_group}
                  onChange={(e) => setFormData({ ...formData, blood_group: e.target.value })}
                  className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white font-bold"
                >
                  {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((bg) => (
                    <option key={bg} value={bg}>{bg}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-gray-300 font-semibold mb-1">Units Needed (1-50)</label>
                <input
                  type="number"
                  min="1"
                  max="50"
                  required
                  value={formData.units_needed}
                  onChange={(e) => setFormData({ ...formData, units_needed: parseInt(e.target.value) || 1 })}
                  className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
                />
              </div>
            </div>

            <div>
              <label className="block text-gray-300 font-semibold mb-1">Hospital / Emergency Center</label>
              <input
                type="text"
                required
                value={formData.hospital_name}
                onChange={(e) => setFormData({ ...formData, hospital_name: e.target.value })}
                placeholder="e.g. City General Trauma Center"
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
              />
            </div>

            <LocationPicker
              lat={formData.latitude}
              lng={formData.longitude}
              address={formData.hospital_name}
              onLocationChange={({ latitude, longitude, address }) =>
                setFormData((prev) => ({
                  ...prev,
                  latitude,
                  longitude,
                  ...(address ? { hospital_name: address } : {}),
                }))
              }
            />

            <div>
              <label className="block text-gray-300 font-semibold mb-1">Blood Needed By (Medical Deadline)</label>
              <input
                type="datetime-local"
                value={formData.blood_needed_by}
                onChange={(e) => setFormData({ ...formData, blood_needed_by: e.target.value })}
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
              />
            </div>

            <div>
              <label className="block text-gray-300 font-semibold mb-1">Contact Phone Number (SMS OTP)</label>
              <input
                type="tel"
                required
                value={formData.contact_phone}
                onChange={(e) => setFormData({ ...formData, contact_phone: e.target.value })}
                placeholder="+15550001111"
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white font-mono"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 bg-rose-600 hover:bg-rose-700 font-bold text-white rounded-xl shadow-lg shadow-rose-900/50 transition text-sm flex items-center justify-center space-x-2"
            >
              <span>{loading ? 'Sending SMS OTP...' : 'Request SMS Verification OTP'}</span>
            </button>
          </form>
        ) : (
          <form onSubmit={handleVerify} className="space-y-4 text-xs">
            <div className="p-3 bg-dark-900 border border-gray-800 rounded-xl space-y-1">
              <p className="text-gray-300">Enter 6-digit OTP sent to <span className="font-bold text-white font-mono">{formData.contact_phone}</span></p>
            </div>

            <div>
              <label className="block text-gray-300 font-semibold mb-1">6-Digit Verification OTP</label>
              <input
                type="text"
                required
                maxLength="6"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                placeholder="123456"
                className="w-full bg-dark-900 border border-rose-500 rounded-xl px-4 py-3 text-center text-xl font-bold font-mono tracking-widest text-white"
              />
            </div>

            <div className="flex space-x-3">
              <button
                type="button"
                onClick={() => setStep(1)}
                className="w-1/3 py-3 bg-dark-900 hover:bg-gray-800 text-gray-300 font-semibold rounded-xl"
              >
                Back
              </button>
              <button
                type="submit"
                disabled={loading}
                className="w-2/3 py-3 bg-rose-600 hover:bg-rose-700 font-bold text-white rounded-xl shadow-lg shadow-rose-900/50 text-sm"
              >
                {loading ? 'Verifying & Broadcasting...' : 'Verify OTP & Broadcast 25km'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

// ------------------- LANDING PAGE -------------------
function LandingPage({ setActiveTab, loginUser, onOpenEmergency }) {
  return (
    <div className="space-y-12 py-6">
      <div className="text-center max-w-3xl mx-auto space-y-6">
        <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-blood-950/60 border border-blood-800/50 text-blood-400 text-xs font-semibold tracking-wide uppercase">
          <span>⚡ Real-Time Emergency Matching Platform</span>
        </div>
        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white font-heading leading-tight">
          Seconds Save Lives. <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-blood-500 to-rose-400">
            Instant Blood Dispatch.
          </span>
        </h1>
        <p className="text-lg text-gray-300">
          Algorithmic Haversine distance ranking, automated 90-day cooldown enforcement, Fernet government ID encryption, and real-time Socket.IO emergency escalation.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
          <button
            onClick={onOpenEmergency}
            className="w-full sm:w-auto px-8 py-4 bg-rose-600 hover:bg-rose-700 text-white font-extrabold text-base rounded-2xl shadow-xl shadow-rose-900/50 transition glow-red animate-pulse flex items-center justify-center space-x-3 border border-rose-400/40"
          >
            <span className="text-2xl">🚨</span>
            <span>Emergency Request — No Signup Needed</span>
          </button>

          <button
            onClick={() => setActiveTab('signup')}
            className="w-full sm:w-auto px-8 py-4 bg-dark-800 hover:bg-dark-700 text-gray-200 font-bold text-base rounded-2xl border border-gray-700 transition"
          >
            Register as Donor / Hospital
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="glass-card p-6 rounded-2xl border border-gray-800 space-y-3">
          <div className="h-10 w-10 rounded-lg bg-blood-900/50 flex items-center justify-center text-blood-400 text-xl font-bold">
            📡
          </div>
          <h3 className="font-bold text-lg text-white">Live Broadcast Audit Trail</h3>
          <p className="text-sm text-gray-400">
            Requestors track dispatched notifications in real time. Socket.IO status updates (`SENT`, `SEEN`, `ACCEPTED_PENDING_DONATION`, `COMPLETED`, `DECLINED`) patch live without page reload.
          </p>
        </div>

        <div className="glass-card p-6 rounded-2xl border border-gray-800 space-y-3">
          <div className="h-10 w-10 rounded-lg bg-blood-900/50 flex items-center justify-center text-blood-400 text-xl font-bold">
            📥
          </div>
          <h3 className="font-bold text-lg text-white">Donor Notification Inbox</h3>
          <p className="text-sm text-gray-400">
            Incoming emergency broadcasts are persisted and delivered via Socket.IO. Donors can review, mark SEEN, and accept/decline requests with optimistic UI updates.
          </p>
        </div>

        <div className="glass-card p-6 rounded-2xl border border-gray-800 space-y-3">
          <div className="h-10 w-10 rounded-lg bg-blood-900/50 flex items-center justify-center text-blood-400 text-xl font-bold">
            🔒
          </div>
          <h3 className="font-bold text-lg text-white">Exact Unit Fulfillment §4</h3>
          <p className="text-sm text-gray-400">
            Atomic `SELECT FOR UPDATE` row locks guarantee that concurrent donation check-ins never exceed required unit counts.
          </p>
        </div>
      </div>
    </div>
  );
}

// ------------------- LOGIN PAGE -------------------
function LoginPage({ loginUser, setActiveTab }) {
  const [selectedRole, setSelectedRole] = useState('DONOR');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!email.includes('@')) return setError('Please enter a valid email address.');
    if (!password) return setError('Please enter your password.');

    setLoading(true);
    try {
      const res = await api.login({ email, password });
      loginUser(res.access_token, res.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto py-8">
      <div className="glass-card p-8 rounded-2xl border border-gray-800 space-y-6">
        <div className="text-center space-y-2">
          <h2 className="text-2xl font-bold text-white font-heading">Sign In</h2>
          <p className="text-xs text-gray-400">Select your portal role to log in</p>
        </div>

        <div className="grid grid-cols-3 gap-2 p-1.5 bg-dark-900 rounded-xl border border-gray-800">
          <button
            type="button"
            onClick={() => setSelectedRole('DONOR')}
            className={`py-2.5 px-3 rounded-lg text-xs font-bold transition flex flex-col items-center justify-center space-y-1 ${
              selectedRole === 'DONOR'
                ? 'bg-blood-600 text-white shadow-lg shadow-blood-900/50'
                : 'text-gray-400 hover:text-white hover:bg-dark-800'
            }`}
          >
            <span className="text-base">🩸</span>
            <span>Donor</span>
          </button>
          <button
            type="button"
            onClick={() => setSelectedRole('REQUESTOR')}
            className={`py-2.5 px-3 rounded-lg text-xs font-bold transition flex flex-col items-center justify-center space-y-1 ${
              selectedRole === 'REQUESTOR'
                ? 'bg-blood-600 text-white shadow-lg shadow-blood-900/50'
                : 'text-gray-400 hover:text-white hover:bg-dark-800'
            }`}
          >
            <span className="text-base">🏥</span>
            <span>Requestor</span>
          </button>
          <button
            type="button"
            onClick={() => setSelectedRole('ADMIN')}
            className={`py-2.5 px-3 rounded-lg text-xs font-bold transition flex flex-col items-center justify-center space-y-1 ${
              selectedRole === 'ADMIN'
                ? 'bg-amber-600 text-white shadow-lg shadow-amber-900/50'
                : 'text-gray-400 hover:text-white hover:bg-dark-800'
            }`}
          >
            <span className="text-base">🛡️</span>
            <span>Admin</span>
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-blood-950/80 border border-blood-600/50 text-blood-300 text-xs font-semibold">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="user@bloodnet.org"
              className="w-full bg-dark-900 border border-gray-700 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-blood-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full bg-dark-900 border border-gray-700 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-blood-500"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className={`w-full py-3 text-white font-bold rounded-xl text-sm transition shadow-lg ${
              selectedRole === 'ADMIN'
                ? 'bg-amber-600 hover:bg-amber-700 shadow-amber-900/50'
                : 'bg-blood-600 hover:bg-blood-700 shadow-blood-900/50'
            }`}
          >
            {loading ? 'Authenticating...' : `Sign In as ${selectedRole}`}
          </button>
        </form>

        <div className="text-center text-xs text-gray-400">
          Don't have an account?{' '}
          <button onClick={() => setActiveTab('signup')} className="text-blood-400 font-bold hover:underline">
            Create Account
          </button>
        </div>
      </div>
    </div>
  );
}

// ------------------- SIGNUP PAGE -------------------
function SignupPage({ loginUser, setActiveTab }) {
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('DONOR');

  // Embedded Donor Profile Details
  const [fullName, setFullName] = useState('');
  const [bloodGroup, setBloodGroup] = useState('B+');
  const [address, setAddress] = useState('');
  const [lat, setLat] = useState(0.0);
  const [lng, setLng] = useState(0.0);
  const [govIdType, setGovIdType] = useState('National ID');
  const [govIdNumber, setGovIdNumber] = useState('');
  const [weightKg, setWeightKg] = useState(70);

  const [fieldErrors, setFieldErrors] = useState({});
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const validateForm = () => {
    const errors = {};
    if (!email.includes('@')) errors.email = 'Valid email address is required.';
    if (!/^\+?[0-9]{8,15}$/.test(phone.trim())) errors.phone = 'Valid phone number required (8-15 digits).';
    if (password.length < 6) errors.password = 'Password must be at least 6 characters.';

    if (role === 'DONOR') {
      if (!fullName.trim()) errors.fullName = 'Full legal name is required.';
      if (!address.trim()) errors.address = 'Residential address is required.';
      if (!/^[A-Za-z0-9]{8,16}$/.test(govIdNumber.trim())) errors.govIdNumber = 'Gov ID must be 8-16 alphanumeric characters.';
      if (weightKg < 45 || weightKg > 200) errors.weightKg = 'Weight must be between 45 and 200 kg.';
    }

    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!validateForm()) return;

    setLoading(true);
    try {
      const res = await api.register({ email, phone, password, role });
      localStorage.setItem('bloodnet_token', res.access_token);

      if (role === 'DONOR') {
        await api.registerDonor({
          full_name: fullName.trim(),
          blood_group: bloodGroup,
          latitude: parseFloat(lat) || 0.0,
          longitude: parseFloat(lng) || 0.0,
          address: address.trim(),
          gov_id_type: govIdType,
          gov_id_number: govIdNumber.trim().toUpperCase(),
          weight_kg: parseFloat(weightKg) || 70.0,
        });
      }

      loginUser(res.access_token, res.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto py-8">
      <div className="glass-card p-8 rounded-2xl border border-gray-800 space-y-6">
        <div className="text-center space-y-2">
          <h2 className="text-2xl font-bold text-white font-heading">Create Account</h2>
          <p className="text-xs text-gray-400">Complete account registration to join the network</p>
        </div>

        {error && <div className="p-3 rounded-xl bg-blood-950/80 border border-blood-600/50 text-blood-300 text-xs font-semibold">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Select Account Role</label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setRole('DONOR')}
                className={`py-2.5 rounded-xl text-xs font-bold transition border ${
                  role === 'DONOR'
                    ? 'bg-blood-600 text-white border-blood-500 shadow-lg shadow-blood-900/50'
                    : 'bg-dark-900 text-gray-400 border-gray-700 hover:text-white'
                }`}
              >
                🩸 Blood Donor
              </button>
              <button
                type="button"
                onClick={() => setRole('REQUESTOR')}
                className={`py-2.5 rounded-xl text-xs font-bold transition border ${
                  role === 'REQUESTOR'
                    ? 'bg-blood-600 text-white border-blood-500 shadow-lg shadow-blood-900/50'
                    : 'bg-dark-900 text-gray-400 border-gray-700 hover:text-white'
                }`}
              >
                🏥 Requestor / Hospital
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="alex@example.com"
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-blood-500"
              />
              {fieldErrors.email && <p className="text-[11px] text-rose-400 mt-0.5">{fieldErrors.email}</p>}
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Phone Number</label>
              <input
                type="tel"
                required
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+15551234567"
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-blood-500 font-mono"
              />
              {fieldErrors.phone && <p className="text-[11px] text-rose-400 mt-0.5">{fieldErrors.phone}</p>}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 6 characters"
              className="w-full bg-dark-900 border border-gray-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-blood-500"
            />
            {fieldErrors.password && <p className="text-[11px] text-rose-400 mt-0.5">{fieldErrors.password}</p>}
          </div>

          {/* Embedded Donor Registration Details */}
          {role === 'DONOR' && (
            <div className="p-4 bg-dark-950/80 rounded-2xl border border-blood-900/40 space-y-4 pt-4 mt-2">
              <div className="flex items-center space-x-2 border-b border-gray-800 pb-2">
                <span className="text-blood-400 text-xs font-bold uppercase tracking-wider">📋 Donor Verification Details</span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-gray-300 mb-1">Full Legal Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Alex Mercer"
                    className="w-full bg-dark-900 border border-gray-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-blood-500"
                  />
                  {fieldErrors.fullName && <p className="text-[11px] text-rose-400 mt-0.5">{fieldErrors.fullName}</p>}
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-300 mb-1">Blood Group</label>
                  <select
                    value={bloodGroup}
                    onChange={(e) => setBloodGroup(e.target.value)}
                    className="w-full bg-dark-900 border border-gray-700 rounded-xl px-4 py-2 text-sm text-white font-bold"
                  >
                    {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((bg) => (
                      <option key={bg} value={bg}>{bg}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-300 mb-1">Residential Address / City (Typed or Auto-Geocoded)</label>
                <input
                  type="text"
                  required
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="e.g. 123 Central Park Ave, Metro City"
                  className="w-full bg-dark-900 border border-gray-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-blood-500"
                />
                {fieldErrors.address && <p className="text-[11px] text-rose-400 mt-0.5">{fieldErrors.address}</p>}
              </div>

              <LocationPicker
                lat={lat}
                lng={lng}
                address={address}
                onLocationChange={({ latitude, longitude, address }) => {
                  setLat(latitude);
                  setLng(longitude);
                  if (address) setAddress(address);
                }}
              />

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-300 mb-1">Gov ID Type</label>
                  <select
                    value={govIdType}
                    onChange={(e) => setGovIdType(e.target.value)}
                    className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                  >
                    <option value="National ID">National ID</option>
                    <option value="SSN">SSN</option>
                    <option value="Aadhaar">Aadhaar</option>
                    <option value="Passport">Passport</option>
                    <option value="Driver License">Driver License</option>
                  </select>
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-gray-300 mb-1">Gov ID Number (Fernet Encrypted)</label>
                  <input
                    type="text"
                    required
                    value={govIdNumber}
                    onChange={(e) => setGovIdNumber(e.target.value)}
                    placeholder="e.g. AB12345678"
                    className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-xs text-white font-mono uppercase"
                  />
                  {fieldErrors.govIdNumber && <p className="text-[11px] text-rose-400 mt-0.5">{fieldErrors.govIdNumber}</p>}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-300 mb-1">Weight (kg)</label>
                <input
                  type="number"
                  min="45"
                  max="200"
                  required
                  value={weightKg}
                  onChange={(e) => setWeightKg(e.target.value)}
                  className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                />
                {fieldErrors.weightKg && <p className="text-[11px] text-rose-400 mt-0.5">{fieldErrors.weightKg}</p>}
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-blood-600 hover:bg-blood-700 text-white font-bold rounded-xl text-sm transition shadow-lg shadow-blood-900/50"
          >
            {loading ? 'Creating Account & Profile...' : 'Complete Registration'}
          </button>
        </form>

        <div className="text-center text-xs text-gray-400">
          Already registered?{' '}
          <button onClick={() => setActiveTab('login')} className="text-blood-400 font-bold hover:underline">
            Sign In
          </button>
        </div>
      </div>
    </div>
  );
}

// ------------------- DONOR DASHBOARD PAGE -------------------
function DonorDashboardPage({ onUpdateUnread }) {
  const { socket } = useContext(SocketContext);
  const { showToast } = useContext(AuthContext);
  const [profile, setProfile] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(null);

  const fetchProfileAndNotifications = async () => {
    setLoading(true);
    try {
      const [prof, notifs] = await Promise.all([
        api.getDonorProfile().catch(() => null),
        api.getDonorNotifications().catch(() => []),
      ]);
      setProfile(prof);
      setNotifications(notifs);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProfileAndNotifications();
  }, []);

  useEffect(() => {
    if (!socket) return;

    const handleBroadcast = async (payload) => {
      const updated = await api.getDonorNotifications().catch(() => []);
      setNotifications(updated);
      if (onUpdateUnread) onUpdateUnread();
      if (payload.requestId) {
        api.respondToBroadcast(payload.requestId, 'SEEN').catch(() => {});
      }
    };

    socket.on('new_emergency_broadcast', handleBroadcast);
    return () => {
      socket.off('new_emergency_broadcast', handleBroadcast);
    };
  }, [socket]);

  const handleToggleAvailability = async () => {
    if (!profile) return;
    try {
      const updated = await api.updateAvailability(!profile.is_available);
      setProfile(updated);
      showToast(`Availability set to ${updated.is_available ? 'Available' : 'Unavailable'}`);
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleRespondNotification = async (reqId, action) => {
    setActionLoading(reqId + action);
    setNotifications((prev) =>
      prev.map((n) => (n.request_id === reqId ? { ...n, status: action === 'ACCEPTED' ? 'ACCEPTED_PENDING_DONATION' : action, responded_at: new Date().toISOString() } : n))
    );

    try {
      const res = await api.respondToBroadcast(reqId, action);
      showToast(res.message || `Response '${action}' recorded`);
      if (onUpdateUnread) onUpdateUnread();
      fetchProfileAndNotifications();
    } catch (err) {
      showToast(err.message, 'error');
      fetchProfileAndNotifications();
    } finally {
      setActionLoading(null);
    }
  };

  if (loading) {
    return <div className="text-center py-12 text-gray-400">Loading donor portal...</div>;
  }

  const unreadCount = notifications.filter((n) => n.status === 'SENT' || n.status === 'SEEN').length;
  const isInCooldown = profile?.next_eligible_date && new Date(profile.next_eligible_date) > new Date();

  return (
    <div className="space-y-8 py-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white font-heading">Donor Portal</h2>
          <p className="text-xs text-gray-400">Manage your profile, donation eligibility, and emergency broadcast inbox</p>
        </div>

        {profile && (
          <div className="flex items-center space-x-3">
            <CountdownTimer lastDonationDate={profile.last_donation_date} nextEligibleDate={profile.next_eligible_date} />
            <button
              onClick={handleToggleAvailability}
              className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-2 ${
                profile.is_available
                  ? 'bg-emerald-600 hover:bg-emerald-700 text-white glow-green'
                  : 'bg-gray-800 hover:bg-gray-700 text-gray-300'
              }`}
            >
              <span className={`h-2.5 w-2.5 rounded-full ${profile.is_available ? 'bg-emerald-300 animate-pulse' : 'bg-gray-500'}`}></span>
              <span>{profile.is_available ? 'Available to Donate' : 'Unavailable'}</span>
            </button>
          </div>
        )}
      </div>

      {profile && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Profile Overview Card */}
          <div className="glass-card p-6 rounded-2xl border border-gray-800 space-y-4">
            <div className="flex items-center space-x-4">
              <div className="h-16 w-16 rounded-2xl bg-gradient-to-br from-blood-600 to-rose-700 flex items-center justify-center font-extrabold text-2xl text-white shadow-lg">
                {profile.blood_group}
              </div>
              <div>
                <h3 className="font-bold text-lg text-white">{profile.full_name}</h3>
                <p className="text-xs text-gray-400">{profile.address}</p>
                <div className="mt-2">
                  <StatusBadge status={profile.verification_status} />
                </div>
              </div>
            </div>

            <div className="border-t border-gray-800 pt-4 space-y-2 text-xs">
              <div className="flex justify-between text-gray-400">
                <span>Gov ID ({profile.gov_id_type}):</span>
                <span className="font-mono text-gray-200">{profile.gov_id_number_masked}</span>
              </div>
              <div className="flex justify-between text-gray-400">
                <span>Total Donations:</span>
                <span className="font-bold text-blood-400">{profile.total_donations} Units</span>
              </div>
              <div className="flex justify-between text-gray-400">
                <span>Last Donation:</span>
                <span className="text-gray-200">
                  {profile.last_donation_date ? new Date(profile.last_donation_date).toLocaleDateString() : 'Never'}
                </span>
              </div>
              <div className="flex justify-between text-gray-400">
                <span>Next Eligible Date:</span>
                <span className="font-bold text-emerald-400">
                  {profile.next_eligible_date ? new Date(profile.next_eligible_date).toLocaleDateString() : 'Eligible Now'}
                </span>
              </div>
            </div>
          </div>

          {/* Emergency Alert Response Inbox */}
          <div className="glass-card p-6 rounded-2xl border border-gray-800 md:col-span-2 space-y-4">
            <div className="flex items-center justify-between border-b border-gray-800 pb-3">
              <div className="flex items-center space-x-2">
                <h3 className="font-bold text-lg text-white">📥 Emergency Broadcast Inbox</h3>
                {unreadCount > 0 && (
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-500 text-white animate-pulse">
                    {unreadCount} Unread
                  </span>
                )}
              </div>
              <span className="text-xs text-gray-400">Live Socket.IO Sync</span>
            </div>

            {profile.verification_status !== 'VERIFIED' ? (
              <div className="p-6 bg-amber-950/40 border border-amber-800/40 rounded-xl text-center space-y-2">
                <p className="text-amber-300 font-semibold text-sm">Account Pending Admin Verification</p>
                <p className="text-xs text-amber-400/80">
                  Your encrypted Government ID is being reviewed by an administrator. Broadcast alerts will be visible once approved.
                </p>
              </div>
            ) : notifications.length === 0 ? (
              <div className="p-8 bg-dark-900 border border-gray-800 rounded-xl text-center text-xs text-gray-400">
                No active emergency broadcasts targeted to your location.
              </div>
            ) : (
              <div className="space-y-3">
                {notifications.map((n) => (
                  <div
                    key={n.id}
                    className={`p-4 rounded-xl border transition space-y-3 ${
                      n.status === 'SENT' || n.status === 'SEEN'
                        ? 'bg-blood-950/20 border-blood-500/50 shadow-lg glow-red'
                        : 'bg-dark-900/60 border-gray-800'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="font-bold text-sm text-white">Patient: {n.patient_name}</span>
                        <span className="ml-3 px-2.5 py-0.5 rounded text-xs font-black bg-blood-600 text-white">
                          {n.blood_group} Needed ({n.units_needed} Units)
                        </span>
                      </div>
                      <StatusBadge status={n.status} />
                    </div>

                    <div className="grid grid-cols-2 gap-2 text-xs text-gray-400">
                      <div>Hospital: <span className="text-gray-200 font-semibold">{n.hospital_name}</span></div>
                      <div>Distance: <span className="text-emerald-400 font-bold">{n.distance_km} km</span></div>
                      <div>Urgency: <span className="text-amber-400 font-semibold">{n.urgency_level}</span></div>
                      <div>Received: <span className="text-gray-300">{new Date(n.sent_at).toLocaleTimeString()}</span></div>
                    </div>

                    {(n.status === 'SENT' || n.status === 'SEEN') && (
                      <div className="flex items-center space-x-3 pt-2 border-t border-gray-800/80">
                        <button
                          onClick={() => handleRespondNotification(n.request_id, 'ACCEPTED')}
                          disabled={isInCooldown || !!actionLoading}
                          title={isInCooldown ? `In 90-day cooldown until ${new Date(profile.next_eligible_date).toLocaleDateString()}` : ''}
                          className={`flex-1 py-2 font-bold text-white text-xs rounded-xl shadow transition ${
                            isInCooldown
                              ? 'bg-gray-700 text-gray-400 cursor-not-allowed border border-gray-600'
                              : 'bg-emerald-600 hover:bg-emerald-700'
                          }`}
                        >
                          {isInCooldown
                            ? `In 90d Cooldown until ${new Date(profile.next_eligible_date).toLocaleDateString()}`
                            : actionLoading === n.request_id + 'ACCEPTED'
                            ? 'Reserving Slot...'
                            : 'Accept & Reserve Slot'}
                        </button>
                        <button
                          onClick={() => handleRespondNotification(n.request_id, 'DECLINED')}
                          disabled={!!actionLoading}
                          className="flex-1 py-2 bg-dark-800 hover:bg-rose-950 text-gray-300 hover:text-rose-300 border border-gray-700 hover:border-rose-600 font-bold text-xs rounded-xl transition"
                        >
                          Decline
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// ------------------- REQUESTOR DASHBOARD PAGE -------------------
function RequestorDashboardPage() {
  const { socket } = useContext(SocketContext);
  const { showToast } = useContext(AuthContext);
  const [requests, setRequests] = useState([]);
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [broadcasts, setBroadcasts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [broadcastRadius, setBroadcastRadius] = useState(10.0);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [broadcasting, setBroadcasting] = useState(false);

  const fetchRequests = async () => {
    setLoading(true);
    try {
      const data = await api.getRequests();
      setRequests(data);
      if (data.length > 0 && !selectedRequest) {
        setSelectedRequest(data[0]);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchBroadcasts = async (reqId) => {
    if (!reqId) return;
    try {
      const logs = await api.getRequestBroadcasts(reqId);
      setBroadcasts(logs);
    } catch (err) {
      setBroadcasts([]);
    }
  };

  useEffect(() => {
    fetchRequests();
  }, []);

  useEffect(() => {
    if (selectedRequest) {
      fetchBroadcasts(selectedRequest.id);
    }
  }, [selectedRequest]);

  // Socket.IO Live Patching of Broadcast Logs
  useEffect(() => {
    if (!socket) return;

    const handleDonorUpdate = (payload) => {
      console.log('Live Donor Update:', payload);
      if (selectedRequest && payload.requestId === selectedRequest.id) {
        setBroadcasts((prev) =>
          prev.map((b) =>
            b.donor_id === payload.donorId
              ? { ...b, status: payload.status, responded_at: new Date().toISOString() }
              : b
          )
        );
        fetchRequests();
      }
    };

    socket.on('donor_response_updated', handleDonorUpdate);
    return () => {
      socket.off('donor_response_updated', handleDonorUpdate);
    };
  }, [socket, selectedRequest]);

  const handleTriggerBroadcast = async () => {
    if (!selectedRequest) return;
    setBroadcasting(true);
    try {
      const res = await api.broadcastRequest(selectedRequest.id, broadcastRadius);
      showToast(res.message || 'Broadcast dispatched');
      fetchBroadcasts(selectedRequest.id);
      fetchRequests();
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setBroadcasting(false);
    }
  };

  const handleCancel = async (reqId) => {
    try {
      await api.cancelRequest(reqId);
      showToast('Request cancelled');
      fetchRequests();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  if (loading) {
    return <div className="text-center py-12 text-gray-400">Loading requestor hub...</div>;
  }

  return (
    <div className="space-y-8 py-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white font-heading">Requestor Hub</h2>
          <p className="text-xs text-gray-400">Create blood requests, trigger donor broadcasts, and track live response audit trails</p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="px-5 py-2.5 rounded-xl text-xs font-bold bg-blood-600 hover:bg-blood-700 text-white shadow-lg shadow-blood-900/50 transition flex items-center space-x-2"
        >
          <span>➕</span>
          <span>Post New Blood Request</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Requests Side List */}
        <div className="space-y-4">
          <h3 className="font-bold text-sm text-gray-300 uppercase tracking-wider">Active Patient Requests ({requests.length})</h3>

          {requests.length === 0 ? (
            <div className="glass-card p-6 rounded-2xl text-center text-xs text-gray-400">
              No blood requests posted yet.
            </div>
          ) : (
            <div className="space-y-3">
              {requests.map((r) => {
                const isOverdue = r.blood_needed_by && new Date(r.blood_needed_by) < new Date() && r.status !== 'FULFILLED' && r.status !== 'CANCELLED';
                return (
                  <div
                    key={r.id}
                    onClick={() => setSelectedRequest(r)}
                    className={`p-4 rounded-2xl border cursor-pointer transition space-y-3 ${
                      selectedRequest?.id === r.id
                        ? 'glass-card border-blood-500/80 shadow-lg glow-red'
                        : 'bg-dark-800/40 border-gray-800 hover:border-gray-700'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-sm text-white">{r.patient_name}</span>
                      <span className="px-2 py-0.5 rounded font-black text-xs bg-blood-600 text-white">{r.blood_group}</span>
                    </div>

                    <UnitProgressBar unitsNeeded={r.units_needed} unitsCommitted={r.units_committed || 0} unitsFulfilled={r.units_fulfilled} />

                    {r.blood_needed_by && (
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-gray-400">Needed by: <span className="text-gray-200 font-semibold">{new Date(r.blood_needed_by).toLocaleString()}</span></span>
                        {isOverdue && (
                          <span className="px-2 py-0.5 rounded bg-rose-950 text-rose-300 border border-rose-800 font-bold text-[10px] animate-pulse">
                            ⚠️ Overdue
                          </span>
                        )}
                      </div>
                    )}

                    <div className="flex items-center justify-between text-xs pt-1">
                      <StatusBadge status={r.status} />
                      {r.priority_score && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800">
                          Priority: {r.priority_score}
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Selected Request Detail & Live Donor Audit Trail */}
        <div className="lg:col-span-2 space-y-6">
          {selectedRequest ? (
            <>
              {/* Request Info Card */}
              <div className="glass-card p-6 rounded-2xl border border-gray-800 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-800 pb-4">
                  <div>
                    <h3 className="font-bold text-xl text-white">{selectedRequest.patient_name}</h3>
                    <p className="text-xs text-gray-400">{selectedRequest.hospital_name}</p>
                  </div>

                  <div className="flex items-center space-x-3">
                    <StatusBadge status={selectedRequest.status} />
                    {selectedRequest.status !== 'CANCELLED' && selectedRequest.status !== 'FULFILLED' && (
                      <button
                        onClick={() => handleCancel(selectedRequest.id)}
                        className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-dark-900 text-rose-400 hover:bg-rose-950 border border-rose-800"
                      >
                        Cancel Request
                      </button>
                    )}
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div>Blood Needed: <span className="font-bold text-white">{selectedRequest.blood_group}</span></div>
                  <div>Urgency: <span className="font-semibold text-amber-400">{selectedRequest.urgency_level}</span></div>
                  <div>Units: <span className="font-semibold text-emerald-400">{selectedRequest.units_fulfilled} verified / {selectedRequest.units_needed}</span></div>
                  <div>Medical Deadline: <span className="text-gray-200">{selectedRequest.blood_needed_by ? new Date(selectedRequest.blood_needed_by).toLocaleString() : 'None Set'}</span></div>
                </div>

                {/* Broadcast Control Bar */}
                {selectedRequest.status !== 'CANCELLED' && selectedRequest.status !== 'FULFILLED' && (
                  <div className="p-4 bg-dark-950 rounded-xl border border-gray-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-3">
                    <div className="flex items-center space-x-2">
                      <label className="text-xs text-gray-300 font-semibold">Broadcast Radius:</label>
                      <select
                        value={broadcastRadius}
                        onChange={(e) => setBroadcastRadius(parseFloat(e.target.value))}
                        className="bg-dark-900 border border-gray-700 rounded-lg px-2.5 py-1 text-xs text-white font-bold"
                      >
                        <option value="5.0">5 km Radius</option>
                        <option value="10.0">10 km Radius</option>
                        <option value="25.0">25 km Radius</option>
                        <option value="50.0">50 km Radius</option>
                      </select>
                    </div>

                    <button
                      onClick={handleTriggerBroadcast}
                      disabled={broadcasting}
                      className="px-5 py-2 rounded-xl text-xs font-bold bg-rose-600 hover:bg-rose-700 text-white shadow-lg shadow-rose-900/50 transition flex items-center justify-center space-x-2"
                    >
                      <span>📡</span>
                      <span>{broadcasting ? 'Broadcasting Alert...' : 'Dispatch Broadcast Alert'}</span>
                    </button>
                  </div>
                )}
              </div>

              {/* Live Broadcasted Donors & Responses Table */}
              <div className="glass-card p-6 rounded-2xl border border-gray-800 space-y-4">
                <div className="flex items-center justify-between border-b border-gray-800 pb-3">
                  <div className="flex items-center space-x-2">
                    <h3 className="font-bold text-base text-white">📡 Broadcasted Donors & Live Responses</h3>
                    <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-950 text-emerald-400 border border-emerald-800">
                      Live Socket Sync
                    </span>
                  </div>
                  <span className="text-xs text-gray-400">{broadcasts.length} Donors Notified</span>
                </div>

                {broadcasts.length === 0 ? (
                  <div className="p-8 bg-dark-900 rounded-xl text-center text-xs text-gray-500">
                    No broadcast notifications sent yet. Select a radius and click "Dispatch Broadcast Alert".
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-gray-800 text-gray-400 font-semibold">
                          <th className="pb-2">Donor Name</th>
                          <th className="pb-2">Group</th>
                          <th className="pb-2">Distance</th>
                          <th className="pb-2">Status Response</th>
                          <th className="pb-2">Sent Time</th>
                          <th className="pb-2">Response Time</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-800/60">
                        {broadcasts.map((b) => (
                          <tr key={b.id} className="hover:bg-dark-800/40">
                            <td className="py-3 font-semibold text-white">{b.donor_name}</td>
                            <td className="py-3 font-bold text-blood-400">{b.blood_group}</td>
                            <td className="py-3 text-emerald-400 font-mono">{b.distance_km} km</td>
                            <td className="py-3">
                              <StatusBadge status={b.status} />
                            </td>
                            <td className="py-3 text-gray-400">{new Date(b.sent_at).toLocaleTimeString()}</td>
                            <td className="py-3 text-gray-400">{b.responded_at ? new Date(b.responded_at).toLocaleTimeString() : '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="glass-card p-12 rounded-2xl text-center text-gray-400 text-sm">
              Select a blood request from the left panel to view live response details.
            </div>
          )}
        </div>
      </div>

      {isModalOpen && (
        <CreateRequestModal
          onClose={() => setIsModalOpen(false)}
          onCreated={() => {
            setIsModalOpen(false);
            fetchRequests();
          }}
        />
      )}
    </div>
  );
}

function CreateRequestModal({ onClose, onCreated }) {
  const { showToast } = useContext(AuthContext);
  const [formData, setFormData] = useState({
    patient_name: '',
    blood_group: 'B+',
    units_needed: 2,
    hospital_name: '',
    latitude: 0.0,
    longitude: 0.0,
    urgency_level: 'NORMAL',
    blood_needed_by: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!formData.patient_name.trim()) return setError('Please enter patient name.');
    if (!formData.hospital_name.trim()) return setError('Please enter hospital name.');

    const payload = {
      ...formData,
      blood_needed_by: formData.blood_needed_by ? new Date(formData.blood_needed_by).toISOString() : null
    };

    setLoading(true);
    try {
      await api.createRequest(payload);
      showToast('Blood request created successfully');
      onCreated();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="glass-modal p-6 rounded-2xl max-w-lg w-full space-y-6 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-lg text-white">Post Blood Request</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white text-lg font-bold">✕</button>
        </div>

        {error && <div className="p-3 bg-blood-950 text-blood-300 text-xs rounded-xl">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          <div>
            <label className="block text-gray-300 font-semibold mb-1">Patient Name</label>
            <input
              type="text"
              required
              value={formData.patient_name}
              onChange={(e) => setFormData({ ...formData, patient_name: e.target.value })}
              placeholder="e.g. Sarah Connor"
              className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-gray-300 font-semibold mb-1">Blood Group Needed</label>
              <select
                value={formData.blood_group}
                onChange={(e) => setFormData({ ...formData, blood_group: e.target.value })}
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white font-bold"
              >
                {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((bg) => (
                  <option key={bg} value={bg}>{bg}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-gray-300 font-semibold mb-1">Units Needed (1-50)</label>
              <input
                type="number"
                min="1"
                max="50"
                required
                value={formData.units_needed}
                onChange={(e) => setFormData({ ...formData, units_needed: parseInt(e.target.value) || 1 })}
                className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-gray-300 font-semibold mb-1">Hospital Name / Location</label>
            <input
              type="text"
              required
              value={formData.hospital_name}
              onChange={(e) => setFormData({ ...formData, hospital_name: e.target.value })}
              placeholder="e.g. Metro City General Hospital"
              className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
            />
          </div>

          <LocationPicker
            lat={formData.latitude}
            lng={formData.longitude}
            address={formData.hospital_name}
            onLocationChange={({ latitude, longitude, address }) =>
              setFormData((prev) => ({
                ...prev,
                latitude,
                longitude,
                ...(address ? { hospital_name: address } : {}),
              }))
            }
          />

          <div>
            <label className="block text-gray-300 font-semibold mb-1">Blood Needed By (Medical Deadline)</label>
            <input
              type="datetime-local"
              value={formData.blood_needed_by}
              onChange={(e) => setFormData({ ...formData, blood_needed_by: e.target.value })}
              className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
            />
          </div>

          <div>
            <label className="block text-gray-300 font-semibold mb-1">Urgency Level</label>
            <select
              value={formData.urgency_level}
              onChange={(e) => setFormData({ ...formData, urgency_level: e.target.value })}
              className="w-full bg-dark-900 border border-gray-700 rounded-xl px-3 py-2 text-white"
            >
              <option value="NORMAL">NORMAL (Standard Priority)</option>
              <option value="HIGH">HIGH Priority</option>
              <option value="CRITICAL_EMERGENCY">CRITICAL EMERGENCY (Instant 25km Broadcast)</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-blood-600 hover:bg-blood-700 font-bold text-white rounded-xl shadow-lg shadow-blood-900/50"
          >
            {loading ? 'Submitting...' : 'Post Request'}
          </button>
        </form>
      </div>
    </div>
  );
}

// ------------------- ADMIN DASHBOARD PAGE -------------------
function AdminDashboardPage() {
  const { showToast } = useContext(AuthContext);
  const [telemetry, setTelemetry] = useState(null);
  const [loading, setLoading] = useState(true);

  // Drill-down Modal State
  const [activeModal, setActiveModal] = useState(null); // 'pending_donors' | 'requests' | 'broadcasts' | 'donations' | 'nearby'
  const [modalData, setModalData] = useState([]);
  const [modalPage, setModalPage] = useState(1);
  const [modalTotal, setModalTotal] = useState(0);
  const [modalLoading, setModalLoading] = useState(false);

  // Pure Nearby Search State
  const [nearbyLat, setNearbyLat] = useState(12.9716);
  const [nearbyLng, setNearbyLng] = useState(77.5946);
  const [nearbyRadius, setNearbyRadius] = useState(50.0);

  const loadTelemetry = async () => {
    setLoading(true);
    try {
      const telem = await api.getTelemetry();
      setTelemetry(telem);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTelemetry();
  }, []);

  const openDrillDownModal = async (type, page = 1) => {
    setActiveModal(type);
    setModalPage(page);
    setModalLoading(true);
    try {
      if (type === 'pending_donors') {
        const data = await api.getPendingDonors();
        setModalData(data);
        setModalTotal(data.length);
      } else if (type === 'requests') {
        const res = await api.getAdminRequests('OPEN,IN_PROGRESS', null, page);
        setModalData(res.items || []);
        setModalTotal(res.total || 0);
      } else if (type === 'broadcasts') {
        const res = await api.getAdminBroadcasts(page);
        setModalData(res.items || []);
        setModalTotal(res.total || 0);
      } else if (type === 'donations') {
        const res = await api.getAdminDonations('COMMITTED', page);
        setModalData(res.items || []);
        setModalTotal(res.total || 0);
      } else if (type === 'all_donations') {
        const res = await api.getAdminDonations('', page);
        setModalData(res.items || []);
        setModalTotal(res.total || 0);
      } else if (type === 'nearby') {
        const res = await api.getAdminNearbyDonors(nearbyLat, nearbyLng, nearbyRadius);
        setModalData(res);
        setModalTotal(res.length);
      }
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setModalLoading(false);
    }
  };

  const handleVerifyDonor = async (donorId, action) => {
    try {
      await api.verifyDonorAction(donorId, action);
      showToast(`Donor ${action === 'APPROVE' ? 'Approved' : 'Rejected'} successfully`);
      loadTelemetry();
      openDrillDownModal('pending_donors', modalPage);
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleVerifyDonation = async (donationId) => {
    try {
      await api.verifyDonation(donationId, 'VERIFY');
      showToast('Donation verified & unit count fulfilled');
      loadTelemetry();
      openDrillDownModal('donations', modalPage);
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleEscalateRequest = async (requestId) => {
    try {
      await api.emergencyEscalate(requestId);
      showToast('Request escalated to CRITICAL_EMERGENCY');
      openDrillDownModal('requests', modalPage);
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleCancelRequest = async (requestId) => {
    try {
      await api.cancelRequest(requestId);
      showToast('Blood request cancelled / withdrawn successfully');
      openDrillDownModal('requests', modalPage);
      loadTelemetry();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-8 py-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white font-heading">Admin Console</h2>
          <p className="text-xs text-gray-400">Click operational stat cards for drill-downs or launch pure distance nearby donor density search</p>
        </div>

        <button
          onClick={() => openDrillDownModal('nearby')}
          className="px-4 py-2 rounded-xl text-xs font-bold bg-sky-600 hover:bg-sky-700 text-white shadow-lg transition flex items-center space-x-2"
        >
          <span>🌐</span>
          <span>Nearby Donor Density Search (Pure Haversine §1.4)</span>
        </button>
      </div>

      {/* Interactive Stat Cards (Clickable Drill-Down) */}
      {telemetry && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
          <div
            onClick={() => openDrillDownModal('pending_donors')}
            className="glass-card p-5 rounded-2xl border border-amber-500/30 hover:border-amber-500/60 cursor-pointer transition glow-amber group"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-gray-400 group-hover:text-amber-300">Pending Approvals</span>
              <span className="text-xs">📋</span>
            </div>
            <p className="text-3xl font-extrabold text-amber-400 mt-2">{telemetry.pending_donors}</p>
            <span className="text-[10px] text-amber-400/80 mt-1 block">Click to review IDs →</span>
          </div>

          <div
            onClick={() => openDrillDownModal('requests')}
            className="glass-card p-5 rounded-2xl border border-sky-500/30 hover:border-sky-500/60 cursor-pointer transition group"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-gray-400 group-hover:text-sky-300">Active Requests</span>
              <span className="text-xs">🩸</span>
            </div>
            <p className="text-3xl font-extrabold text-sky-400 mt-2">{telemetry.active_requests}</p>
            <span className="text-[10px] text-sky-400/80 mt-1 block">Click to view priority list →</span>
          </div>

          <div
            onClick={() => openDrillDownModal('broadcasts')}
            className="glass-card p-5 rounded-2xl border border-indigo-500/30 hover:border-indigo-500/60 cursor-pointer transition group"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-gray-400 group-hover:text-indigo-300">Broadcasts Sent</span>
              <span className="text-xs">📡</span>
            </div>
            <p className="text-3xl font-extrabold text-indigo-400 mt-2">{telemetry.total_requests}</p>
            <span className="text-[10px] text-indigo-400/80 mt-1 block">Click to view logs →</span>
          </div>

          <div
            onClick={() => openDrillDownModal('donations')}
            className="glass-card p-5 rounded-2xl border border-emerald-500/30 hover:border-emerald-500/60 cursor-pointer transition group"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-gray-400 group-hover:text-emerald-300">Pending Verification</span>
              <span className="text-xs">⏳</span>
            </div>
            <p className="text-3xl font-extrabold text-emerald-400 mt-2">{telemetry.total_donations_completed}</p>
            <span className="text-[10px] text-emerald-400/80 mt-1 block">Click to verify check-ins →</span>
          </div>

          <div
            onClick={() => openDrillDownModal('all_donations')}
            className="glass-card p-5 rounded-2xl border border-violet-500/30 hover:border-violet-500/60 cursor-pointer transition group"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-gray-400 group-hover:text-violet-300">All Donations</span>
              <span className="text-xs">📊</span>
            </div>
            <p className="text-3xl font-extrabold text-violet-400 mt-2">{(telemetry.total_donations_completed || 0)}</p>
            <span className="text-[10px] text-violet-400/80 mt-1 block">Click to view full list →</span>
          </div>
        </div>
      )}

      {/* Drill-Down Drawer / Modal */}
      {activeModal && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-modal p-6 rounded-2xl max-w-4xl w-full space-y-6 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-gray-800 pb-3">
              <div>
                <h3 className="font-bold text-lg text-white">
                  {activeModal === 'pending_donors' && '📋 Pending Donor Approvals'}
                  {activeModal === 'requests' && '🩸 Active Patient Requests (Priority Ranked)'}
                  {activeModal === 'broadcasts' && '📡 Sent Broadcast Logs'}
                  {activeModal === 'donations' && '✅ Check-in Verification Queue'}
                  {activeModal === 'all_donations' && '📊 All Donations — Full Record'}
                  {activeModal === 'nearby' && '🌐 Pure Distance Nearby Donor Density Search (§1.4)'}
                </h3>
                <p className="text-xs text-gray-400">Total Records: {modalTotal}</p>
              </div>

              <button onClick={() => setActiveModal(null)} className="text-gray-400 hover:text-white font-bold text-lg">✕</button>
            </div>

            {activeModal === 'nearby' && (
              <div className="p-4 bg-dark-900 border border-gray-800 rounded-xl space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                  <div>
                    <label className="block text-gray-300 font-semibold mb-1">Center Lat</label>
                    <input
                      type="number"
                      step="0.0001"
                      value={nearbyLat}
                      onChange={(e) => setNearbyLat(parseFloat(e.target.value))}
                      className="w-full bg-dark-950 border border-gray-700 rounded-lg px-2.5 py-1 text-white font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-gray-300 font-semibold mb-1">Center Lng</label>
                    <input
                      type="number"
                      step="0.0001"
                      value={nearbyLng}
                      onChange={(e) => setNearbyLng(parseFloat(e.target.value))}
                      className="w-full bg-dark-950 border border-gray-700 rounded-lg px-2.5 py-1 text-white font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-gray-300 font-semibold mb-1">Radius (km)</label>
                    <input
                      type="number"
                      value={nearbyRadius}
                      onChange={(e) => setNearbyRadius(parseFloat(e.target.value))}
                      className="w-full bg-dark-950 border border-gray-700 rounded-lg px-2.5 py-1 text-white font-mono"
                    />
                  </div>
                </div>

                <button
                  onClick={() => openDrillDownModal('nearby')}
                  className="w-full py-2 bg-sky-600 hover:bg-sky-700 text-white font-bold text-xs rounded-lg"
                >
                  Run Pure Distance Density Query (No Compatibility/Cooldown Filters)
                </button>
              </div>
            )}

            {modalLoading ? (
              <div className="text-center py-12 text-gray-400">Loading drill-down data...</div>
            ) : modalData.length === 0 ? (
              <div className="p-8 text-center text-xs text-gray-500">No records found.</div>
            ) : (
              <div className="space-y-3">
                {activeModal === 'pending_donors' && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {modalData.map((d) => (
                      <div key={d.id} className="p-4 bg-dark-900 border border-amber-500/20 rounded-xl space-y-3">
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-white text-sm">{d.full_name}</span>
                          <span className="px-2 py-0.5 rounded font-black text-xs bg-blood-600 text-white">{d.blood_group}</span>
                        </div>
                        <div className="text-xs text-gray-400 space-y-1 font-mono">
                          <div>Address: <span className="text-gray-200">{d.address}</span></div>
                          <div>ID Type: <span className="text-gray-200">{d.gov_id_type}</span></div>
                          <div>Decrypted ID: <span className="text-amber-400 font-bold">{d.gov_id_number_decrypted}</span></div>
                        </div>
                        <div className="flex space-x-2 pt-2">
                          <button
                            onClick={() => handleVerifyDonor(d.id, 'APPROVE')}
                            className="flex-1 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-lg shadow"
                          >
                            ✓ Approve
                          </button>
                          <button
                            onClick={() => handleVerifyDonor(d.id, 'REJECT')}
                            className="flex-1 py-1.5 bg-rose-600 hover:bg-rose-700 text-white font-bold text-xs rounded-lg shadow"
                          >
                            ✕ Reject
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {activeModal === 'requests' && (
                  <div className="space-y-3">
                    {modalData.map((r) => (
                      <div key={r.id} className="p-4 bg-dark-900 border border-gray-800 rounded-xl space-y-3 text-xs">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center space-x-2">
                            <span className="font-bold text-sm text-white">{r.patient_name}</span>
                            <span className="px-2 py-0.5 rounded bg-amber-950 text-amber-300 font-bold border border-amber-800">
                              Priority: {r.priority_score || 'N/A'}
                            </span>
                          </div>
                          <StatusBadge status={r.status} />
                        </div>
                        <UnitProgressBar unitsNeeded={r.units_needed} unitsCommitted={r.units_committed || 0} unitsFulfilled={r.units_fulfilled} />
                        <div className="flex justify-between text-gray-400">
                          <span>Hospital: {r.hospital_name}</span>
                          <span>Urgency: {r.urgency_level}</span>
                          <span>Medical Deadline: {r.blood_needed_by ? new Date(r.blood_needed_by).toLocaleString() : 'None'}</span>
                        </div>
                        <div className="flex space-x-2 pt-1">
                          {r.urgency_level !== 'CRITICAL_EMERGENCY' && r.status !== 'CANCELLED' && r.status !== 'FULFILLED' && (
                            <button
                              onClick={() => handleEscalateRequest(r.id)}
                              className="flex-1 py-1.5 bg-rose-600 hover:bg-rose-700 text-white font-bold text-xs rounded-lg"
                            >
                              Escalate Emergency
                            </button>
                          )}
                          {r.status !== 'CANCELLED' && r.status !== 'FULFILLED' && (
                            <button
                              onClick={() => handleCancelRequest(r.id)}
                              className="flex-1 py-1.5 bg-dark-950 hover:bg-rose-950 text-rose-400 hover:text-rose-300 border border-rose-800 font-bold text-xs rounded-lg"
                            >
                              🚫 Withdraw Request
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {activeModal === 'broadcasts' && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-gray-800 text-gray-400 font-semibold">
                          <th className="pb-2">Donor</th>
                          <th className="pb-2">Group</th>
                          <th className="pb-2">Distance</th>
                          <th className="pb-2">Status</th>
                          <th className="pb-2">Sent Time</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-800">
                        {modalData.map((b) => (
                          <tr key={b.id}>
                            <td className="py-2.5 font-semibold text-white">{b.donor_name}</td>
                            <td className="py-2.5 font-bold text-blood-400">{b.blood_group}</td>
                            <td className="py-2.5 text-emerald-400 font-mono">{b.distance_km} km</td>
                            <td className="py-2.5"><StatusBadge status={b.status} /></td>
                            <td className="py-2.5 text-gray-400">{new Date(b.sent_at).toLocaleTimeString()}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {activeModal === 'all_donations' && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-gray-800 text-gray-400 font-semibold">
                          <th className="pb-2 pr-4">Donor</th>
                          <th className="pb-2 pr-4">Blood Group</th>
                          <th className="pb-2 pr-4">Units</th>
                          <th className="pb-2 pr-4">Status</th>
                          <th className="pb-2 pr-4">Donated At</th>
                          <th className="pb-2">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-800">
                        {modalData.map((d) => (
                          <tr key={d.id} className="hover:bg-dark-900/60 transition">
                            <td className="py-2.5 pr-4 font-semibold text-white">{d.donor_name}</td>
                            <td className="py-2.5 pr-4 font-bold text-blood-400">{d.donor_blood_group}</td>
                            <td className="py-2.5 pr-4 text-gray-300 font-mono">{d.units_donated}</td>
                            <td className="py-2.5 pr-4"><StatusBadge status={d.status} /></td>
                            <td className="py-2.5 pr-4 text-gray-400">{d.donated_at ? new Date(d.donated_at).toLocaleString() : '—'}</td>
                            <td className="py-2.5">
                              {d.status === 'COMMITTED' ? (
                                <button
                                  onClick={() => handleVerifyDonation(d.id)}
                                  className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-lg text-[11px] shadow"
                                >
                                  ✓ Verify
                                </button>
                              ) : (
                                <span className="text-gray-600 text-[11px]">—</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {activeModal === 'donations' && (
                  <div className="space-y-3">
                    {modalData.map((d) => (
                      <div key={d.id} className="p-4 bg-dark-900 border border-gray-800 rounded-xl flex items-center justify-between text-xs">
                        <div>
                          <div className="font-bold text-white">{d.donor_name} ({d.donor_blood_group})</div>
                          <div className="text-gray-400 text-[11px]">Units: {d.units_donated} • Donated: {new Date(d.donated_at).toLocaleTimeString()}</div>
                        </div>
                        {d.status === 'COMMITTED' ? (
                          <button
                            onClick={() => handleVerifyDonation(d.id)}
                            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-lg shadow"
                          >
                            ✓ Verify Donation
                          </button>
                        ) : (
                          <StatusBadge status={d.status} />
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {activeModal === 'nearby' && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-gray-800 text-gray-400 font-semibold">
                          <th className="pb-2">Donor Name</th>
                          <th className="pb-2">Group</th>
                          <th className="pb-2">Pure Haversine Distance</th>
                          <th className="pb-2">Verification</th>
                          <th className="pb-2">Availability</th>
                          <th className="pb-2">Last Donation</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-800">
                        {modalData.map((d) => (
                          <tr key={d.id}>
                            <td className="py-2.5 font-semibold text-white">{d.full_name}</td>
                            <td className="py-2.5 font-bold text-blood-400">{d.blood_group}</td>
                            <td className="py-2.5 text-emerald-400 font-mono font-bold">{d.distance_km} km</td>
                            <td className="py-2.5"><StatusBadge status={d.verification_status} /></td>
                            <td className="py-2.5 text-gray-300">{d.is_available ? 'Available' : 'Unavailable'}</td>
                            <td className="py-2.5 text-gray-400">{d.last_donation_date ? new Date(d.last_donation_date).toLocaleDateString() : 'Never'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {activeModal !== 'nearby' && (
                  <div className="flex items-center justify-between pt-4 border-t border-gray-800 text-xs text-gray-400">
                    <button
                      disabled={modalPage <= 1}
                      onClick={() => openDrillDownModal(activeModal, modalPage - 1)}
                      className="px-3 py-1.5 bg-dark-900 border border-gray-700 rounded-lg hover:text-white disabled:opacity-50"
                    >
                      ← Previous
                    </button>
                    <span>Page {modalPage}</span>
                    <button
                      disabled={modalPage * 25 >= modalTotal}
                      onClick={() => openDrillDownModal(activeModal, modalPage + 1)}
                      className="px-3 py-1.5 bg-dark-900 border border-gray-700 rounded-lg hover:text-white disabled:opacity-50"
                    >
                      Next →
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// Render Application
const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<App />);
