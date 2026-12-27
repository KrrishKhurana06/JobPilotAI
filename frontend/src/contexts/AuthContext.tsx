import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ApiError, AUTH_EXPIRED_EVENT, tokenStore } from "../services/api/client";
import { api } from "../services/api/endpoints";
import type { User } from "../types/api";

export type AuthStatus = "loading" | "authenticated" | "anonymous" | "offline";

interface AuthValue {
  status: AuthStatus;
  user: User | null;
  /** Set when the session ended unexpectedly, so the login screen can explain why. */
  sessionNotice: string | null;
  signIn: (email: string, password: string) => Promise<User | null>;
  register: (input: { email: string; password: string; full_name?: string }) => Promise<void>;
  signOut: () => Promise<void>;
  refreshUser: () => Promise<User | null>;
  patchUser: (patch: Partial<User>) => void;
  clearNotice: () => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>(() => (tokenStore.get() ? "loading" : "anonymous"));
  const [user, setUser] = useState<User | null>(null);
  const [sessionNotice, setSessionNotice] = useState<string | null>(null);
  const statusRef = useRef<AuthStatus>(status);
  statusRef.current = status;

  const refreshUser = useCallback(async (): Promise<User | null> => {
    try {
      const me = await api.me();
      setUser(me);
      setStatus("authenticated");
      return me;
    } catch (err) {
      if (err instanceof ApiError && err.isUnauthorized) {
        setUser(null);
        setStatus("anonymous");
        return null;
      }
      if (err instanceof ApiError && err.isNetwork) {
        setStatus("offline");
        return null;
      }
      if (err instanceof ApiError && err.isUnavailable) {
        // Token present, but the backend has no /me route. Keep the session without guessing profile data.
        setUser(null);
        setStatus("authenticated");
        return null;
      }
      setStatus("authenticated");
      return null;
    }
  }, []);

  // Restore the session on first load.
  useEffect(() => {
    if (!tokenStore.get()) return;
    void refreshUser();
  }, [refreshUser]);

  // Global listener: any 401 on an authenticated call ends the session.
  useEffect(() => {
    const onExpired = () => {
      const wasAuthenticated = statusRef.current === "authenticated";
      setUser(null);
      setStatus("anonymous");
      if (wasAuthenticated) setSessionNotice("Your session expired. Please sign in again.");
    };
    window.addEventListener(AUTH_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, onExpired);
  }, []);

  const signIn = useCallback(
    async (email: string, password: string) => {
      await api.login(email, password);
      setSessionNotice(null);
      const me = await refreshUser();
      if (!me) {
        // Logged in, but profile route unavailable: keep a minimal, honest identity.
        setStatus("authenticated");
      }
      return me;
    },
    [refreshUser],
  );

  const register = useCallback(
    async (input: { email: string; password: string; full_name?: string }) => {
      const res = await api.register(input);
      if (res && "access_token" in res && typeof res.access_token === "string") {
        tokenStore.set(res.access_token);
        await refreshUser();
        return;
      }
      await signIn(input.email, input.password);
    },
    [refreshUser, signIn],
  );

  const signOut = useCallback(async () => {
    await api.logout();
    tokenStore.clear();
    setUser(null);
    setStatus("anonymous");
  }, []);

  const patchUser = useCallback((patch: Partial<User>) => {
    setUser((prev) => (prev ? { ...prev, ...patch } : prev));
  }, []);

  const clearNotice = useCallback(() => setSessionNotice(null), []);

  const value = useMemo<AuthValue>(
    () => ({ status, user, sessionNotice, signIn, register, signOut, refreshUser, patchUser, clearNotice }),
    [status, user, sessionNotice, signIn, register, signOut, refreshUser, patchUser, clearNotice],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
