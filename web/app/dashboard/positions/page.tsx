'use client';

import { useEffect, useState } from 'react';
import { BarChart3 } from 'lucide-react';

const API_BASE = '/api/backend';

type Position = {
    ticket: number;
    symbol: string;
    type: string;
    volume: number;
    profit: number;
    price_open: number;
    price_current: number;
    sl: number;
    tp: number;
    time: string;
};

export default function PositionsPage() {
    const [positions, setPositions] = useState<Position[]>([]);

    useEffect(() => {
        fetchPositions();
        const interval = setInterval(fetchPositions, 10000);
        return () => clearInterval(interval);
    }, []);

    async function fetchPositions() {
        try {
            const res = await fetch(`${API_BASE}/positions`);
            if (res.ok) {
                const data = await res.json();
                setPositions(data.positions ?? []);
            }
        } catch { /* ignore */ }
    }

    return (
        <div className="space-y-4">
            <div className="flex items-center gap-3">
                <BarChart3 className="h-5 w-5 text-brand-400" />
                <h2 className="text-lg font-semibold text-white">Posições & Ordens</h2>
                <span className="rounded-full bg-surface-card px-2 py-0.5 text-xs text-slate-400">
                    {positions.length} aberta{positions.length !== 1 ? 's' : ''}
                </span>
            </div>

            <div className="card p-0">
                {positions.length === 0 ? (
                    <div className="flex flex-col items-center justify-center py-16 text-sm text-slate-500">
                        <BarChart3 className="mb-3 h-10 w-10 text-slate-700" />
                        Nenhuma posição aberta.
                    </div>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full text-left text-sm">
                            <thead>
                                <tr className="border-b border-border text-xs text-slate-500">
                                    <th className="p-4">Ticket</th>
                                    <th className="p-4">Símbolo</th>
                                    <th className="p-4">Tipo</th>
                                    <th className="p-4">Volume</th>
                                    <th className="p-4">Abertura</th>
                                    <th className="p-4">Atual</th>
                                    <th className="p-4">SL</th>
                                    <th className="p-4">TP</th>
                                    <th className="p-4 text-right">P&L</th>
                                </tr>
                            </thead>
                            <tbody>
                                {positions.map((p) => (
                                    <tr key={p.ticket} className="border-b border-border/50 hover:bg-surface-secondary/50">
                                        <td className="p-4 font-mono text-xs text-slate-400">{p.ticket}</td>
                                        <td className="p-4 font-medium text-white">{p.symbol}</td>
                                        <td className="p-4">
                                            <span className={`rounded px-2 py-0.5 text-xs font-medium ${p.type === 'BUY'
                                                    ? 'bg-emerald-500/15 text-emerald-400'
                                                    : 'bg-red-500/15 text-red-400'
                                                }`}>
                                                {p.type}
                                            </span>
                                        </td>
                                        <td className="p-4 text-slate-300">{p.volume}</td>
                                        <td className="p-4 font-mono text-slate-300">{p.price_open}</td>
                                        <td className="p-4 font-mono text-slate-300">{p.price_current}</td>
                                        <td className="p-4 font-mono text-slate-400">{p.sl || '—'}</td>
                                        <td className="p-4 font-mono text-slate-400">{p.tp || '—'}</td>
                                        <td className={`p-4 text-right font-mono font-medium ${p.profit >= 0 ? 'text-emerald-400' : 'text-red-400'
                                            }`}>
                                            ${p.profit.toFixed(2)}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}
