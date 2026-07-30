import { create } from 'zustand/react';

type User = any;

interface AuthState {
    token: string | null;
    user: User | null;
    setToken: (t: string | null) => void;
    setUser: (u: User | null) => void;
    login: (token: string, user?: User | null) => void;
    logout: () => void;
    isAuthenticated: () => boolean;
}

function parseJwtExpiry(token: string | null): number | null {
    if (!token) return null;
    try {
        const parts = token.split('.');
        if (parts.length < 2) return null;
        const payload = JSON.parse(atob(parts[1].replace(/-/g, '+').replace(/_/g, '/')));
        return payload?.exp ? payload.exp * 1000 : null;
    } catch (e) {
        return null;
    }
}

export const useAuthStore = create<AuthState>((set, get) => ({
    token: typeof localStorage !== 'undefined' ? localStorage.getItem('gv_token') : null,
    user: null,
    setToken: (t) => {
        try {
            if (t) localStorage.setItem('gv_token', t);
            else localStorage.removeItem('gv_token');
        } catch (e) { }
        set({ token: t });
    },
    setUser: (u) => set({ user: u }),
    login: (token, user) => {
        try { localStorage.setItem('gv_token', token); } catch (e) { }
        set({ token, user: user ?? null });
    },
    logout: () => {
        try { localStorage.removeItem('gv_token'); } catch (e) { }
        set({ token: null, user: null });
        window.location.href = '/login';
    },
    isAuthenticated: () => {
        const token = get().token;
        if (!token) return false;
        const exp = parseJwtExpiry(token);
        if (!exp) return true;
        return Date.now() < exp;
    },
}));
