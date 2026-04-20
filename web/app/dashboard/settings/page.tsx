'use client';

import { useEffect, useState } from 'react';
import { Loader2, Settings as SettingsIcon, ExternalLink } from 'lucide-react';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3000';

type SettingsConfig = {
    trading?: {
        allowed_hours?: {
            start?: string;
            end?: string;
        };
        [key: string]: unknown;
    };
    [key: string]: unknown;
};

export default function SettingsPage() {
    const [loaded, setLoaded] = useState(false);
    const [error, setError] = useState(false);
    const [settings, setSettings] = useState<SettingsConfig | null>(null);
    const [hoursStart, setHoursStart] = useState('');
    const [hoursEnd, setHoursEnd] = useState('');
    const [savingHours, setSavingHours] = useState(false);
    const [hoursMessage, setHoursMessage] = useState('');

    useEffect(() => {
        fetch('/api/backend/settings')
            .then(res => {
                if (!res.ok) {
                    setError(true);
                    return null;
                }
                return res.json();
            })
            .then(data => {
                if (!data) return;
                setSettings(data);
                setHoursStart(data.trading?.allowed_hours?.start || '');
                setHoursEnd(data.trading?.allowed_hours?.end || '');
                setLoaded(true);
            })
            .catch(() => setError(true));
    }, []);

    async function saveTradingHours() {
        if (!settings || !hoursStart || !hoursEnd) return;

        setSavingHours(true);
        setHoursMessage('');

        const nextSettings: SettingsConfig = {
            ...settings,
            trading: {
                ...(settings.trading || {}),
                allowed_hours: {
                    start: hoursStart,
                    end: hoursEnd,
                },
            },
        };

        try {
            const res = await fetch('/api/backend/settings', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(nextSettings),
            });

            if (!res.ok) throw new Error('Falha ao salvar horario.');

            setSettings(nextSettings);
            setHoursMessage('Horario salvo. Reinicie o bot para aplicar com seguranca.');
        } catch {
            setHoursMessage('Nao foi possivel salvar o horario.');
        } finally {
            setSavingHours(false);
        }
    }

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

            <div className="rounded-lg border border-white/10 bg-surface-secondary p-4">
                <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
                    <div>
                        <h3 className="text-sm font-semibold text-white">Horario de negociacao</h3>
                        <p className="mt-1 text-sm text-text-secondary">
                            O backend usa este intervalo para permitir ou bloquear novas entradas.
                        </p>
                    </div>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-[150px_150px_auto]">
                        <label className="flex flex-col gap-1 text-sm text-text-secondary">
                            Inicio
                            <input
                                type="time"
                                value={hoursStart}
                                onChange={event => setHoursStart(event.target.value)}
                                className="rounded-lg border border-white/10 bg-surface-primary px-3 py-2 text-white outline-none focus:border-brand-400"
                            />
                        </label>
                        <label className="flex flex-col gap-1 text-sm text-text-secondary">
                            Fim
                            <input
                                type="time"
                                value={hoursEnd}
                                onChange={event => setHoursEnd(event.target.value)}
                                className="rounded-lg border border-white/10 bg-surface-primary px-3 py-2 text-white outline-none focus:border-brand-400"
                            />
                        </label>
                        <button
                            type="button"
                            onClick={saveTradingHours}
                            disabled={savingHours || !hoursStart || !hoursEnd}
                            className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                            {savingHours ? 'Salvando...' : 'Salvar'}
                        </button>
                    </div>
                </div>
                {hoursMessage && (
                    <p className="mt-3 text-sm text-text-secondary">{hoursMessage}</p>
                )}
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
