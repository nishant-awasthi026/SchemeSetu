// Optional sign-in. The app works fully as a guest; an account keeps the profile
// on the server so it can be loaded on another device.
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { fetchMe, getToken, login as apiLogin, register as apiRegister, setToken } from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [serverProfile, setServerProfile] = useState(null);
  const [checking, setChecking] = useState(Boolean(getToken()));

  useEffect(() => {
    if (!getToken()) return;
    fetchMe()
      .then((me) => {
        setUser(me.user);
        setServerProfile(me.profile);
      })
      .catch((error) => {
        if (error.status === 401) setToken(null);
      })
      .finally(() => setChecking(false));
  }, []);

  const accept = useCallback((result) => {
    setToken(result.access_token);
    setUser(result.user);
    setServerProfile(result.profile ?? null);
    return result;
  }, []);

  const login = useCallback((email, password) => apiLogin(email, password).then(accept), [accept]);
  const register = useCallback((name, email, password) => apiRegister(name, email, password).then(accept), [accept]);
  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    setServerProfile(null);
  }, []);

  const value = useMemo(
    () => ({ user, serverProfile, checking, login, register, logout }),
    [user, serverProfile, checking, login, register, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}
