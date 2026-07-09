const origin = window.location.origin;

function isLocalHost(hostname) {
  return hostname === "localhost" || hostname === "127.0.0.1";
}

function detectDefaultApiBase() {
  if (!origin || origin === "null" || origin === "file://") {
    return "http://127.0.0.1:8000";
  }

  // For localhost/127.0.0.1, always default API to :8000 unless already on :8000.
  if (isLocalHost(window.location.hostname) && window.location.port !== "8000") {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }

  return origin;
}

function normalizeLocalApiBase(url) {
  if (!url || typeof url !== "string") return "";
  try {
    const parsed = new URL(url);

    // Keep localhost and 127.0.0.1 consistent with current page host so SameSite cookies work.
    if (isLocalHost(window.location.hostname) && isLocalHost(parsed.hostname) && parsed.hostname !== window.location.hostname) {
      parsed.hostname = window.location.hostname;
    }

    // Local API should resolve to backend on :8000.
    if (isLocalHost(parsed.hostname) && parsed.port !== "8000") {
      parsed.port = "8000";
    }

    return parsed.origin;
  } catch {
    return url.replace(/\/+$/, "");
  }
}

const DEFAULT_API_BASE = detectDefaultApiBase();

function getCookie(name) {
  // Safe cookie read for simple name=value cookies
  const m = document.cookie.match(new RegExp(`(?:^|;\\s*)${name}=([^;]*)`));
  return m ? decodeURIComponent(m[1]) : "";
}

async function parseResponseBody(res) {
  const contentType = res.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  return isJson ? await res.json().catch(() => null) : await res.text().catch(() => "");
}

function fallbackBasesForAuth() {
  const out = [];
  if (origin && origin !== "null" && origin !== "file://") out.push(origin);
  if (isLocalHost(window.location.hostname)) {
    out.push(`${window.location.protocol}//${window.location.hostname}:8000`);
  }

  const dedup = [];
  for (const base of out.map(normalizeLocalApiBase)) {
    if (base && !dedup.includes(base)) dedup.push(base);
  }
  return dedup;
}

export function getApiBase() {
  const stored = localStorage.getItem("API_BASE");
  return stored ? normalizeLocalApiBase(stored) : DEFAULT_API_BASE;
}

export function setApiBase(url) {
  if (!url || typeof url !== "string") return;
  localStorage.setItem("API_BASE", normalizeLocalApiBase(url.replace(/\/+$/, "")));
}

async function apiFetch(path, { method = "GET", body, headers = {} } = {}) {
  const pathWithSlash = path.startsWith("/") ? path : `/${path}`;
  const makeUrl = (base) => `${base}${pathWithSlash}`;
  const url = makeUrl(getApiBase());

  const finalHeaders = { ...headers };
  if (body !== undefined && !(body instanceof FormData)) {
    finalHeaders["Content-Type"] = finalHeaders["Content-Type"] || "application/json";
  }

  // Automatically attach CSRF token for state-changing requests
  const m = method.toUpperCase();
  if (m !== "GET" && m !== "HEAD" && m !== "OPTIONS") {
    const csrf = getCookie("csrf_token");
    if (csrf) finalHeaders["X-CSRF-Token"] = csrf;
  }

  const requestInit = {
    method: m,
    credentials: "include",
    headers: finalHeaders,
    body: body === undefined ? undefined : (body instanceof FormData ? body : JSON.stringify(body)),
  };

  let res;
  try {
    res = await fetch(url, requestInit);
  } catch (networkErr) {
    if (m === "GET" && pathWithSlash === "/auth/me") {
      for (const candidateBase of fallbackBasesForAuth()) {
        if (makeUrl(candidateBase) === url) continue;
        try {
          const retryRes = await fetch(makeUrl(candidateBase), requestInit);
          if (retryRes.ok) {
            setApiBase(candidateBase);
            return await parseResponseBody(retryRes);
          }
        } catch {
          // Continue trying candidates.
        }
      }
    }
    throw networkErr;
  }

  if (!res.ok && m === "GET" && pathWithSlash === "/auth/me") {
    for (const candidateBase of fallbackBasesForAuth()) {
      if (makeUrl(candidateBase) === url) continue;
      try {
        const retryRes = await fetch(makeUrl(candidateBase), requestInit);
        if (retryRes.ok) {
          setApiBase(candidateBase);
          return await parseResponseBody(retryRes);
        }
      } catch {
        // Continue trying candidates.
      }
    }
  }

  const data = await parseResponseBody(res);

  if (!res.ok) {
    const detail =
      (data && typeof data === "object" && (data.detail || data.message)) ||
      (typeof data === "string" && data) ||
      `Request failed (${res.status})`;
    const err = new Error(detail);
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
}

export function apiGet(path) {
  return apiFetch(path, { method: "GET" });
}

export function apiPost(path, body, headers) {
  return apiFetch(path, { method: "POST", body, headers });
}

export function apiPut(path, body, headers) {
  return apiFetch(path, { method: "PUT", body, headers });
}

export function apiDelete(path, body, headers) {
  return apiFetch(path, { method: "DELETE", body, headers });
}
