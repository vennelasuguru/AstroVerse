const API_URL = import.meta.env.DEV
  ? ""
  : (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export function clearLegacyTokens() {
  try {
    localStorage.removeItem("astroverse_token");
  } catch {
    // ignore storage errors
  }
}

export async function apiRequest(path, options = {}) {
  const { method = "GET", body, headers = {} } = options;
  const reqHeaders = { ...headers };
  if (body !== undefined) {
    reqHeaders["Content-Type"] = "application/json";
  }

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      credentials: "include",
      headers: reqHeaders,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("Unable to reach the AstroVerse server. Check that the backend is running.");
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  }

  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/api/auth/")) {
      window.dispatchEvent(new CustomEvent("astroverse:unauthorized"));
    }
    let message = `Request failed (${response.status})`;
    if (data && typeof data.detail === "string") {
      message = data.detail;
    } else if (data && Array.isArray(data.detail)) {
      message = data.detail.map((item) => item.msg || String(item)).join("; ");
    }
    const err = new Error(message);
    err.status = response.status;
    err.data = data;
    throw err;
  }

  return data;
}

export { API_URL };
