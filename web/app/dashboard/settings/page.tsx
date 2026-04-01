'use client';

import { useEffect, useState } from 'react';
import { Loader2, Settings as SettingsIcon, ExternalLink } from 'lucide-react';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3000';

export default function SettingsPage() {
    const [loaded, setLoaded] = useState(false);
    const [error, setError] = useState(false);

    useEffect(() => {
        fetch('/api/backend/settings')
            .then(res => {
                if (res.ok) setLoaded(true);
                else setError(true);
            })
            .catch(() => setError(true));
    }, []);

    if (error) {
        return (
            <div className="flex flex-col items-center justify-center py-20 gap-4">
                <p className="text-red-400">Não foi possível conectar à API do VPS.</p>
                <button
                    onClick={() => { setError(false); setLoaded(false); window.location.reload(); }}
                    className="px-4 py-2 rounded bg-brand-500 text-white hover:bg-brand-600"
                >
                    Tentar novamente
                </button>
            </div>
        );
    }

    if (!loaded) {
        return (
            <div className="flex items-center justify-center py-20">
                <Loader2 className="h-6 w-6 animate-spin text-brand-400" />
            </div>
        );
    }

    return (
        <div className="space-y-4">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <SettingsIcon className="h-5 w-5 text-brand-400" />
                    <h2 className="text-lg font-semibold text-white">Configurações</h2>
                </div>
                <a
                    href={`${API_URL}/#tab-settings`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-sm text-brand-400 hover:text-brand-300"
                >
                    <ExternalLink className="h-4 w-4" />
                    Abrir em nova aba
                </a>
            </div>

            <div className="rounded-lg overflow-hidden border border-white/10"
                style={{ height: 'calc(100vh - 160px)' }}>
                <iframe
                    src={`${API_URL}/#tab-settings`}
                    className="w-full h-full border-0"
                    title="Oracle Pro Settings"
                />
            </div>
        </div>
    );
}
