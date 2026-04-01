'use client';

import { useEffect, useState } from 'react';
import { Save, Loader2, Settings as SettingsIcon } from 'lucide-react';

const API_BASE = '/api/backend';

export default function SettingsPage() {
    const [settings, setSettings] = useState<Record<string, any> | null>(null);
    const [saving, setSaving] = useState(false);
    const [message, setMessage] = useState('');
    const [loadError, setLoadError] = useState(false);

    useEffect(() => {
        fetchSettings();
    }, []);

    async function fetchSettings() {
        try {
            const res = await fetch(`${API_BASE}/settings`);
            if (res.ok) {
                const data = await res.json();
                if (data && !data.error) {
                    setSettings(data);
                } else {
                    setLoadError(true);
                }
            } else {
                setLoadError(true);
            }
        } catch {
            setLoadError(true);
        }
    }

    async function saveSettings() {
        if (!settings) return;
        setSaving(true);
        setMessage('');
        try {
            const res = await fetch(`${API_BASE}/settings`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(settings),
            });
            const data = await res.json();
            setMessage(data.message ?? 'Salvo!');
        } catch {
            setMessage('Erro ao salvar.');
        }
        setSaving(false);
    }

    if (!settings) {
        return (
            <div className="flex flex-col items-center justify-center py-20 gap-4">
                {loadError ? (
                    <>
                        <p className="text-red-400">Não foi possível conectar à API do VPS.</p>
                        <button onClick={() => { setLoadError(false); fetchSettings(); }} className="btn-primary px-4 py-2 rounded bg-brand-500 text-white">
                            Tentar novamente
                        </button>
                    </>
                ) : (
                    <Loader2 className="h-6 w-6 animate-spin text-brand-400" />
                )}
            </div>
        );
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <SettingsIcon className="h-5 w-5 text-brand-400" />
                    <h2 className="text-lg font-semibold text-white">Configurações</h2>
                </div>
                <button onClick={saveSettings} disabled={saving} className="btn-primary">
                    {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                    Salvar Tudo
                </button>
            </div>

            {message && (
                <div className="card border-emerald-500/30 bg-emerald-500/5">
                    <p className="text-sm text-emerald-400">{message}</p>
                </div>
            )}

            {/* Trading section */}
            <Section title="Trading">
                <Field
                    label="Timeframe"
                    value={settings.trading?.timeframe ?? ''}
                    onChange={(v) => setSettings({ ...settings, trading: { ...settings.trading, timeframe: v } })}
                />
                <Field
                    label="Lot Size"
                    type="number"
                    value={settings.trading?.lot_size ?? 0.01}
                    onChange={(v) => setSettings({ ...settings, trading: { ...settings.trading, lot_size: parseFloat(v) } })}
                />
                <Field
                    label="Max Posições Total"
                    type="number"
                    value={settings.trading?.max_positions_total ?? 6}
                    onChange={(v) => setSettings({ ...settings, trading: { ...settings.trading, max_positions_total: parseInt(v) } })}
                />
            </Section>

            {/* Risk section */}
            <Section title="Gestão de Risco">
                <Field
                    label="Risco por Trade (%)"
                    type="number"
                    value={settings.risk?.max_risk_per_trade_pct ?? 1.5}
                    onChange={(v) => setSettings({ ...settings, risk: { ...settings.risk, max_risk_per_trade_pct: parseFloat(v) } })}
                />
                <Field
                    label="Perda Diária Máx (%)"
                    type="number"
                    value={settings.risk?.max_daily_loss_pct ?? 5}
                    onChange={(v) => setSettings({ ...settings, risk: { ...settings.risk, max_daily_loss_pct: parseFloat(v) } })}
                />
                <Field
                    label="ATR SL Multiplier"
                    type="number"
                    value={settings.risk?.atr_sl_multiplier ?? 2.0}
                    onChange={(v) => setSettings({ ...settings, risk: { ...settings.risk, atr_sl_multiplier: parseFloat(v) } })}
                />
                <Field
                    label="ATR TP Multiplier"
                    type="number"
                    value={settings.risk?.atr_tp_multiplier ?? 3.0}
                    onChange={(v) => setSettings({ ...settings, risk: { ...settings.risk, atr_tp_multiplier: parseFloat(v) } })}
                />
            </Section>

            {/* AI section */}
            <Section title="Inteligência Artificial">
                <Field
                    label="Prob Offset"
                    type="number"
                    value={settings.ai?.signal_thresholds?.prob_offset ?? 0.03}
                    onChange={(v) =>
                        setSettings({
                            ...settings,
                            ai: {
                                ...settings.ai,
                                signal_thresholds: { ...settings.ai?.signal_thresholds, prob_offset: parseFloat(v) },
                            },
                        })
                    }
                />
                <Field
                    label="Min Confidence"
                    type="number"
                    value={settings.ai?.signal_thresholds?.min_confidence ?? 0.18}
                    onChange={(v) =>
                        setSettings({
                            ...settings,
                            ai: {
                                ...settings.ai,
                                signal_thresholds: { ...settings.ai?.signal_thresholds, min_confidence: parseFloat(v) },
                            },
                        })
                    }
                />
            </Section>
        </div>
    );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
    return (
        <div className="card">
            <h3 className="mb-4 text-sm font-semibold text-white">{title}</h3>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{children}</div>
        </div>
    );
}

function Field({
    label,
    value,
    onChange,
    type = 'text',
}: {
    label: string;
    value: string | number;
    onChange: (v: string) => void;
    type?: string;
}) {
    return (
        <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-400">{label}</label>
            <input
                type={type}
                step={type === 'number' ? 'any' : undefined}
                value={value}
                onChange={(e) => onChange(e.target.value)}
                className="input-field text-sm"
            />
        </div>
    );
}
