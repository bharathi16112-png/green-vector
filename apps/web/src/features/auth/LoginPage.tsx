import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../../store/auth.store';
import * as authService from '../../services/auth.service';

export default function LoginPage() {
    const navigate = useNavigate();
    const loginStore = useAuthStore();
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState<string | null>(null);

    const onSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError(null);
        try {
            const data = await authService.login(username, password);
            loginStore.login(data.access_token, null);
            // Fetch the authenticated user profile and store it
            try {
                const me = await authService.getMe();
                loginStore.setUser(me);
            } catch (_) { /* non-fatal — token is valid, user info is optional */ }
            navigate('/ops', { replace: true });
        } catch (err: any) {
            setError(err?.message ?? 'Login failed');
        }
    };

    return (
        <div className="max-w-md mx-auto mt-20 p-6 bg-card border border-border rounded">
            <h2 className="text-xl font-semibold mb-4">Sign in</h2>
            {error && <div className="mb-3 text-sm text-destructive">{error}</div>}
            <form onSubmit={onSubmit} className="space-y-3">
                <div>
                    <label className="block text-xs text-muted-foreground mb-1">Username</label>
                    <input value={username} onChange={(e) => setUsername(e.target.value)} className="w-full px-3 py-2 border border-border rounded bg-background" />
                </div>
                <div>
                    <label className="block text-xs text-muted-foreground mb-1">Password</label>
                    <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3 py-2 border border-border rounded bg-background" />
                </div>
                <div className="flex justify-end">
                    <button className="px-4 py-2 bg-primary text-primary-foreground rounded">Sign in</button>
                </div>
            </form>
        </div>
    );
}
