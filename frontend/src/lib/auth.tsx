import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import type { Role, User } from '../types';
import { api, setUnauthorizedHandler, tokenStore } from './api';

interface AuthCtx {
  user: User | null;
  loading: boolean;
  signIn: (token: string, user: User) => void;
  signOut: () => void;
  setUser: (u: User) => void;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthCtx | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(!!tokenStore.get());

  const signOut = useCallback(() => {
    tokenStore.set(null);
    setUser(null);
  }, []);

  const refresh = useCallback(async () => {
    if (!tokenStore.get()) {
      setLoading(false);
      return;
    }
    try {
      setUser(await api<User>('/api/me'));
    } catch {
      signOut();
    } finally {
      setLoading(false);
    }
  }, [signOut]);

  useEffect(() => {
    setUnauthorizedHandler(signOut);
    refresh();
    return () => setUnauthorizedHandler(null);
  }, [refresh, signOut]);

  const value = useMemo<AuthCtx>(
    () => ({
      user,
      loading,
      signIn: (token, u) => {
        tokenStore.set(token);
        setUser(u);
      },
      signOut,
      setUser,
      refresh,
    }),
    [user, loading, signOut, refresh],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthCtx {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('AuthProvider missing');
  return ctx;
}

export const RequireAuth: React.FC<{ roles?: Role[]; children: React.ReactNode }> = ({ roles, children }) => {
  const { user, loading } = useAuth();
  const loc = useLocation();
  if (loading) return <div className="py-32 flex justify-center"><div className="h-10 w-10 rounded-full border-4 border-emerald-200 border-t-emerald-600 animate-spin" /></div>;
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(loc.pathname + loc.search)}`} replace />;
  if (!user.profile_complete && loc.pathname !== '/profile') return <Navigate to="/profile?first=1" replace />;
  if (roles && !roles.includes(user.role) && user.role !== 'superadmin') return <Navigate to="/" replace />;
  return <>{children}</>;
};
