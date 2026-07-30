export interface LoginResponse {
    access_token: string;
    token_type?: string;
}

const API_BASE = (import.meta.env.VITE_API_BASE as string) || 'http://localhost:8000/api/v1';

import apiClient from '../lib/apiClient';

export async function login(username: string, password: string): Promise<LoginResponse> {
    const res = await apiClient.post<LoginResponse>('/auth/login', { username, password });
    return res.data;
}

export async function getMe() {
    const res = await apiClient.get('/auth/me');
    return res.data;
}
