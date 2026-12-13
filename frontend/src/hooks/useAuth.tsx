// Текущий пользователь и его роль; вход и выход из системы.
import React, { createContext, useContext, useEffect, useState } from "react";
import { authApi } from "../api";
import { getToken, setToken, setUnauthorizedHandler } from "../api/client";
import type { User } from "../api/types";

interface AuthState {
  user: User | null;
  ready: boolean;
  login: (login: string, password: string) => Promise<User>;
  logout: () => void;
}

const AuthContext = createContext<AuthState>(null as unknown as AuthState);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  const logout = () => {
    setToken(null);
    setUser(null);
    window.location.hash = "#/login";
  };

  useEffect(() => {
    setUnauthorizedHandler(logout);
    if (!getToken()) {
      setReady(true);
      return;
    }
    authApi.me().then(setUser).catch(() => setToken(null)).finally(() => setReady(true));
  }, []);

  const login = async (login: string, password: string) => {
    const res = await authApi.login(login, password);
    setToken(res.token);
    setUser(res.user);
    return res.user;
  };

  return <AuthContext.Provider value={{ user, ready, login, logout }}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
