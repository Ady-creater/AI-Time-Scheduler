const BASE_URL = import.meta.env.VITE_API_BASE || "http://localhost:8000";

const ACCESS_TOKEN_KEY = "daybook_access_token";
const REFRESH_TOKEN_KEY = "daybook_refresh_token";

export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function setTokens(accessToken, refreshToken) {
  if (accessToken) {
    localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  }
  if (refreshToken) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  }
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

async function tryRefreshToken() {
  const refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY);
  if (!refreshToken) return false;

  const res = await fetch(`${BASE_URL}/api/users/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  if (!res.ok) {
    clearTokens();
    return false;
  }
  const data = await res.json();
  setTokens(data.access_token, data.refresh_token);
  return true;
}

async function parseError(res, path) {
  const text = await res.text().catch(() => "");
  try {
    const json = JSON.parse(text);
    if (json?.detail) {
      return typeof json.detail === "string"
        ? json.detail
        : JSON.stringify(json.detail);
    }
  } catch {
    // ignore JSON parse failure
  }
  return `Request to ${path} failed (${res.status}): ${text}`;
}

async function request(path, options = {}, retry = true) {
  const token = getAccessToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers });

  if (res.status === 401 && retry) {
    const refreshed = await tryRefreshToken();
    if (refreshed) {
      return request(path, options, false);
    }
    clearTokens();
  }

  if (!res.ok) {
    const err = new Error(await parseError(res, path));
    err.status = res.status;
    throw err;
  }

  if (res.status === 204) return null;
  return res.json();
}

function postJSON(path, body) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function registerUser({ username, email, password }) {
  return postJSON("/api/users/register", { username, email, password });
}

export async function loginUser(username, password) {
  const body = new URLSearchParams({ username, password });
  const res = await fetch(`${BASE_URL}/api/users/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });
  if (!res.ok) {
    throw new Error(await parseError(res, "/api/users/token"));
  }
  const data = await res.json();
  setTokens(data.access_token, data.refresh_token);
  return data;
}

export function logoutUser() {
  clearTokens();
}

export function getCurrentUser() {
  return request("/api/users/me");
}

export function getSavedProfile() {
  return request("/api/profile");
}

export function getSavedSchedule() {
  return request("/api/schedules");
}

export function generateSchedule(profile, health) {
  return postJSON("/api/schedule", { profile, health });
}

export function reviseSchedule(message, schedule) {
  return postJSON("/api/modify", { message, schedule });
}
<<<<<<< HEAD

=======
// Get daily schedule summary
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed
export function getScheduleSummary(schedule) {
  return postJSON("/api/summary", { schedule });
}
