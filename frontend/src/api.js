const KEY = "cm_session";

export const session = {
  get() {
    try {
      return JSON.parse(sessionStorage.getItem(KEY));
    } catch {
      return null;
    }
  },
  set(v) {
    try {
      sessionStorage.setItem(KEY, JSON.stringify(v));
    } catch {
      /* storage unavailable: the user just has to log in again after a reload */
    }
  },
  clear() {
    try {
      sessionStorage.removeItem(KEY);
    } catch {
      /* ignore */
    }
  },
};

function errorText(detail, fallback) {
  if (!detail) return fallback;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => {
        const field = Array.isArray(d.loc) ? d.loc[d.loc.length - 1] : "";
        const msg = (d.msg || "").replace(/^Value error, /, "");
        return field && field !== "body" ? `${field}: ${msg}` : msg;
      })
      .join(". ");
  }
  return fallback;
}

// Empty in dev (Vite proxy) and in the Docker/nginx build; set VITE_API_URL to the backend origin for Vercel/Netlify.
export const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export async function api(path, { method = "GET", body, form, auth = true } = {}) {
  const headers = {};
  const s = session.get();
  if (auth && s?.token) headers.Authorization = `Bearer ${s.token}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const res = await fetch(`${API_BASE}/api/v1${path}`, { method, headers, body: payload });
  if (res.status === 204) return null;
  let data = null;
  try {
    data = await res.json();
  } catch {
    /* non-JSON error body */
  }
  if (!res.ok) {
    if (res.status === 401 && auth && s?.token) {
      session.clear();
      window.location.assign("/login");
    }
    const err = new Error(errorText(data?.detail, `Request failed (${res.status})`));
    err.status = res.status;
    throw err;
  }
  return data;
}

export async function apiBlobUrl(path) {
  const s = session.get();
  const res = await fetch(`${API_BASE}/api/v1${path}`, { headers: s?.token ? { Authorization: `Bearer ${s.token}` } : {} });
  if (!res.ok) return null;
  return URL.createObjectURL(await res.blob());
}
