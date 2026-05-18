/**
 * API client for the Admin Control Panel.
 *
 * @description Centralized HTTP client with JWT auth header injection.
 */

const API_BASE = '/api/v1';

export function getToken() {
  return localStorage.getItem('kt_admin_token');
}

export function setToken(token) {
  localStorage.setItem('kt_admin_token', token);
}

export function clearToken() {
  localStorage.removeItem('kt_admin_token');
}

async function apiRequest(endpoint, options = {}) {
  const token = getToken();
  const headers = { ...options.headers };

  if (!options.isFormData) {
    headers['Content-Type'] = 'application/json';
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  return fetch(`${API_BASE}${endpoint}`, { ...options, headers });
}

/** Login admin and store token. */
export async function login(username, password) {
  const res = await apiRequest('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) { const err = await res.json(); throw new Error(err.detail || 'Login failed'); }
  const data = await res.json();
  setToken(data.access_token);
  return data;
}

/** Get current admin profile. */
export async function getProfile() {
  const res = await apiRequest('/auth/me');
  if (!res.ok) throw new Error('Not authenticated');
  return res.json();
}

/** List all users (admin only). */
export async function listUsers() {
  const res = await apiRequest('/auth/users');
  if (!res.ok) throw new Error('Failed to fetch users');
  return res.json();
}

/** Update user SIDs (admin only). */
export async function updateUserSids(userId, sids) {
  const res = await apiRequest(`/auth/users/${userId}/sids`, {
    method: 'PUT',
    body: JSON.stringify({ sids }),
  });
  if (!res.ok) { const err = await res.json(); throw new Error(err.detail || 'Failed to update SIDs'); }
  return res.json();
}

/** Upload a file for ingestion. */
export async function uploadFile(file, allowedSids = '["builtin\\\\everyone"]', deniedSids = '[]') {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('allowed_sids', allowedSids);
  formData.append('denied_sids', deniedSids);

  const token = getToken();
  const res = await fetch(`${API_BASE}/ingest/upload`, {
    method: 'POST',
    headers: token ? { 'Authorization': `Bearer ${token}` } : {},
    body: formData,
  });
  if (!res.ok) { const err = await res.json(); throw new Error(err.detail || 'Upload failed'); }
  return res.json();
}

/** Configure Confluence sync. */
export async function configureConfluenceSync(config) {
  const res = await apiRequest('/ingest/confluence/sync', {
    method: 'POST',
    body: JSON.stringify(config),
  });
  if (!res.ok) { const err = await res.json(); throw new Error(err.detail || 'Sync config failed'); }
  return res.json();
}

/** Dispatch meeting bot. */
export async function dispatchMeetingBot(meetingUrl, platform) {
  const res = await apiRequest('/ingest/meeting/dispatch', {
    method: 'POST',
    body: JSON.stringify({ meeting_url: meetingUrl, platform }),
  });
  if (!res.ok) { const err = await res.json(); throw new Error(err.detail || 'Dispatch failed'); }
  return res.json();
}

export function logout() { clearToken(); }
