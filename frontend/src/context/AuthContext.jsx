import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, clearLegacyTokens } from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    clearLegacyTokens();
    try {
      const me = await apiRequest("/api/me");
      setUser(me);
      return me;
    } catch {
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  useEffect(() => {
    const handleUnauthorized = () => {
      clearLegacyTokens();
      setUser(null);
    };
    window.addEventListener("astroverse:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("astroverse:unauthorized", handleUnauthorized);
  }, []);

  const login = async (email, password) => {
    clearLegacyTokens();
    const data = await apiRequest("/api/auth/login", {
      method: "POST",
      body: { email, password },
    });
    setUser(data.user);
    return data.user;
  };

  const register = async (name, email, password) => {
    clearLegacyTokens();
    const data = await apiRequest("/api/auth/register", {
      method: "POST",
      body: { name, email, password },
    });
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      await apiRequest("/api/auth/logout", { method: "POST" });
    } catch {
      // still clear client state even if network call fails
    } finally {
      clearLegacyTokens();
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser, setUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
