// ReconX Unified API Client with Automatic Authentication & Session Handling

const TOKEN_KEY = 'reconx_access_token';
const USER_KEY = 'reconx_user';

export function getApiBase() {
  if (typeof window === 'undefined') return '';
  if (window.__HORIZON_API_BASE__) return window.__HORIZON_API_BASE__;
  if (window.location.protocol === 'file:' || !window.location.host) {
    return 'http://127.0.0.1:8000';
  }
  return '';
}

export function resolveUrl(path) {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  const base = getApiBase();
  if (!base) return path;
  return `${base.replace(/\/+$/, '')}/${path.replace(/^\/+/, '')}`;
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export function getSavedUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setSavedUser(user) {
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  } else {
    localStorage.removeItem(USER_KEY);
  }
}

export async function login(username, password) {
  const params = new URLSearchParams();
  params.append('username', username);
  params.append('password', password);

  const res = await fetch(resolveUrl('/api/v1/auth/login'), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded',
    },
    body: params.toString(),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Authentication failed' }));
    throw new Error(err.detail || 'Login failed');
  }

  const data = await res.json();
  setToken(data.access_token);
  setSavedUser({ username, role: 'admin' });
  return data;
}

export async function register(username, email, password, role = 'admin') {
  const res = await fetch(resolveUrl('/api/v1/auth/register'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, email, password, role }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Registration failed' }));
    throw new Error(err.detail || 'Registration failed');
  }

  return await login(username, password);
}

export function logout() {
  setToken(null);
  setSavedUser(null);
}

export async function ensureAuth(forceRefresh = false) {
  let token = getToken();
  if (token && !forceRefresh) {
    return token;
  }

  // Clear stale or expired token
  if (forceRefresh) {
    logout();
  }

  // Attempt automatic analyst authentication for local/lab usage
  try {
    const data = await login('analyst_test', 'Passw0rd1234!');
    return data.access_token;
  } catch (e) {
    console.warn('Auto-login failed, manual login required:', e.message);
    return null;
  }
}

export async function apiFetch(path, options = {}) {
  let token = getToken();
  const headers = { ...(options.headers || {}) };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(options.body);
  }

  const url = resolveUrl(path);
  let res = await fetch(url, { ...options, headers });

  // If 401 Unauthorized (invalid, expired, or rejected token), re-authenticate once
  if (res.status === 401) {
    const newToken = await ensureAuth(true);
    if (newToken) {
      headers['Authorization'] = `Bearer ${newToken}`;
      res = await fetch(url, { ...options, headers });
    }
  }

  return res;
}
