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

export const api = {
  // Auth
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
    const res = await fetch(`${API_BASE}/auth/me`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  // Donors
  registerDonor: async (donorData) => {
    const res = await fetch(`${API_BASE}/donors/register`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(donorData),
    });
    return handleResponse(res);
  },

  getDonorProfile: async () => {
    const res = await fetch(`${API_BASE}/donors/profile`, {
      headers: getHeaders(),
    });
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

  deleteAccount: async () => {
    const res = await fetch(`${API_BASE}/donors/account`, {
      method: 'DELETE',
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  // Requests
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

  // Donations
  checkinDonation: async (checkinData) => {
    const res = await fetch(`${API_BASE}/donations/checkin`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(checkinData),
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

  getDonations: async () => {
    const res = await fetch(`${API_BASE}/donations`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  // Admin
  getPendingDonors: async () => {
    const res = await fetch(`${API_BASE}/admin/pending-donors`, {
      headers: getHeaders(),
    });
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
    const res = await fetch(`${API_BASE}/admin/telemetry`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },
};
