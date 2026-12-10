import { request } from "./http.js";

/** GET /api/health — indexed data size and whether AI answers are on. */
export const fetchHealth = () => request("/health");
