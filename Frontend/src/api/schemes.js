import { request } from "./http.js";

/** POST /api/service — profile in, ranked eligibility cards out. */
export function findSchemes(profile, { signal } = {}) {
  return request("/service", { method: "POST", body: profile, signal });
}
