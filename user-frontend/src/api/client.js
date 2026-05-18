/**
 * API client for the Knowledge Transfer Platform backend.
 *
 * @description Centralized HTTP client with JWT auth header injection.
 * All API calls go through this module — no raw fetch in components.
 */

const API_BASE = '/api/v1';

/**
 * Get the stored auth token from localStorage.
 * @returns {string|null} JWT token or null
 */
export function getToken() {
  return localStorage.getItem('kt_token');
}

/**
 * Store auth token in localStorage.
 * @param {string} token - JWT access token
 */
export function setToken(token) {
  localStorage.setItem('kt_token', token);
}

/**
 * Remove auth token from localStorage.
 */
export function clearToken() {
  localStorage.removeItem('kt_token');
}

/**
 * Make an authenticated API request.
 * @param {string} endpoint - API endpoint path (e.g., '/auth/me')
 * @param {object} options - Fetch options
 * @returns {Promise<Response>} Fetch response
 */
async function apiRequest(endpoint, options = {}) {
  const token = getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  return response;
}

/**
 * Login user and store token.
 * @param {string} username
 * @param {string} password
 * @returns {Promise<object>} Token response data
 */
export async function login(username, password) {
  const res = await apiRequest('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Login failed');
  }
  const data = await res.json();
  setToken(data.access_token);
  return data;
}

/**
 * Register a new user and store token.
 * @param {string} username
 * @param {string} password
 * @param {string|null} email
 * @returns {Promise<object>} Token response data
 */
export async function register(username, password, email = null) {
  const body = { username, password };
  if (email) body.email = email;

  const res = await apiRequest('/auth/register', {
    method: 'POST',
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Registration failed');
  }
  const data = await res.json();
  setToken(data.access_token);
  return data;
}

/**
 * Get current user profile.
 * @returns {Promise<object>} User profile data
 */
export async function getProfile() {
  const res = await apiRequest('/auth/me');
  if (!res.ok) throw new Error('Not authenticated');
  return res.json();
}

/**
 * Send a chat query to the RAG endpoint.
 * @param {string} query - User's question
 * @returns {Promise<object>} RAG response with answer and citations
 */
export async function sendQuery(query) {
  const res = await apiRequest('/search', {
    method: 'POST',
    body: JSON.stringify({ query }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Search failed');
  }
  return res.json();
}

/**
 * Logout — clear stored token.
 */
export function logout() {
  clearToken();
}
