// Shared fetch helper: base URL, auth header, and readable errors.

export const API_BASE = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");

const TOKEN_KEY = "schemesetu.token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

const FIELD_NAMES = {
  name: "Name",
  state: "State",
  district: "District",
  dob: "Date of birth",
  age: "Age",
  gender: "Gender",
  email: "Email",
  occupation: "Work",
  annual_income: "Family income",
  caste: "Category",
  area: "Area",
  password: "Password",
};

/** FastAPI error body -> one readable sentence. */
async function readError(response) {
  let detail;
  try {
    detail = (await response.json()).detail;
  } catch {
    detail = null;
  }
  if (Array.isArray(detail)) {
    const parts = detail.map((item) => {
      const field = item.loc?.[item.loc.length - 1];
      const message = String(item.msg || "").replace(/^Value error, /, "");
      return FIELD_NAMES[field] ? `${FIELD_NAMES[field]}: ${message}` : message;
    });
    return new ApiError(parts.join(" "), response.status);
  }
  if (typeof detail === "string") return new ApiError(detail, response.status);
  if (response.status >= 500) return new ApiError("The server ran into a problem. Try again in a moment.", response.status);
  return new ApiError(`Request failed (${response.status}).`, response.status);
}

export function authHeaders(extra = {}) {
  const token = getToken();
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

export async function request(path, { method = "GET", body, signal } = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      signal,
      headers: authHeaders(body ? { "Content-Type": "application/json" } : {}),
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("Can't reach the SchemeSetu server. Check that the backend is running, then try again.", 0);
  }
  if (!response.ok) throw await readError(response);
  return response.status === 204 ? null : response.json();
}

export { readError };
