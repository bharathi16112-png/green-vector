import axios from 'axios';

const API_BASE = (import.meta.env.VITE_API_BASE as string) || 'http://localhost:8000/api/v1';

const apiClient = axios.create({
    baseURL: API_BASE,
    headers: { 'Content-Type': 'application/json' },
});

apiClient.interceptors.request.use((config) => {
    try {
        const token = localStorage.getItem('gv_token');
        if (token && config.headers) {
            config.headers.Authorization = `Bearer ${token}`;
        }
    } catch (e) {
        // ignore
    }
    return config;
});

apiClient.interceptors.response.use(
    (res) => res,
    (err) => {
        const status = err?.response?.status;
        if (status === 401) {
            try {
                localStorage.removeItem('gv_token');
            } catch (e) { }
            window.location.href = '/login';
        }
        return Promise.reject(err);
    }
);

export default apiClient;
