import { request } from "./http.js";

export const register = (name, email, password) =>
  request("/auth/register", { method: "POST", body: { name, email, password } });

export const login = (email, password) => request("/auth/login", { method: "POST", body: { email, password } });

export const fetchMe = () => request("/auth/me");

export const saveProfile = (profile) => request("/auth/profile", { method: "PUT", body: profile });
