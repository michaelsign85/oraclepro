'use client';

import { useEffect, useState } from 'react';
import {
    Activity,
    TrendingUp,
    TrendingDown,
    DollarSign,
    BarChart3,
    Wifi,
    WifiOff,
    Clock,
} from 'lucide-react';

const API_BASE = '/api/backend';

type BotStatus = {
    running: boolean;
    uptime?: string;
};

type Position = {
    ticket: number;
    symbol: string;
    type: string;
    volume: number;
    profit: number;
    price_open: number;
    sl: number;
    tp: number;
};

type AccountInfo = {
    balance: number;
    equity: number;
    profit: number;
    margin_free: number;
};

export default function DashboardPage() {
    const [status, setStatus] = useState<BotStatus>({ running: false });
    const [positions, setPositions] = useState<Position[]>([]);
    const [account, setAccount] = useState<AccountInfo | null>(null);
    const [connected, setConnected] = useState(false);
    const [lastUpdate, setLastUpdate] = useState<string>('');

    useEffect(() => {
        fetchData();
        const interval = setInterval(fetchData, 15000);
        return () => clearInterval(interval);
    }, []);

    async function fetchData() {
        try {
            const res = await fetch(`${API_BASE}/positions`);
            if (res.ok) {
                const data = await res.json();
                setPositions(data.positions ?? []);
                setAccount(data.account ?? null);
                setConnected(true);
                setStatus({ running: data.bot_running ?? false });
            } else {
                setConnected(false);
            }
            setLastUpdate(new Date().toLocaleTimeString('pt-BR'));
        } catch {
            setConnected(false);
        }
    }

    const totalProfit = positions.reduce((sum, p) => sum + p.profit, 0);

    return (
        <div className="space-y-6">
            {/* Status bar */}
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                    <div className={`flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium ${connected ? 'bg-emerald-500/10 text-emerald-400' : 'bg-red-500/10 text-red-400'
                        }`}>
                        {connected ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
                        {connected ? 'Conectado' : 'Desconectado'}
                    </div>
                    <div className={`flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium ${status.running ? 'bg-emerald-500/10 text-emerald-400' : 'bg-slate-500/10 text-slate-400'
                        }`}>
                        <Activity className="h-3 w-3" />
                        Bot {status.running ? 'Ativo' : 'Parado'}
                    </div>
                </div>
                {lastUpdate && (
                    <span className="flex items-center gap-1 text-xs text-slate-500">
                        <Clock className="h-3 w-3" />
                        Atualizado: {lastUpdate}
                    </span>
                )}
            </div>

            {/* Stats cards */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <StatCard
                    label="Saldo"
                    value={account ? `$${account.balance.toFixed(2)}` : '—'}
                    icon={DollarSign}
                    color="brand"
                />
                <StatCard
                    label="Equity"
                    value={account ? `$${account.equity.toFixed(2)}` : '—'}
                    icon={BarChart3}
                    color="purple"
                />
                <StatCard
                    label="Lucro Aberto"
                    value={account ? `$${account.profit.toFixed(2)}` : '—'}
                    icon={account && account.profit >= 0 ? TrendingUp : TrendingDown}
                    color={account && account.profit >= 0 ? 'emerald' : 'red'}
                />
                <StatCard
                    label="Posições Abertas"
                    value={positions.length.toString()}
                    icon={Activity}
                    color="amber"
                />
            </div>

            {/* Positions table */}
            <div className="card">
                <h3 className="mb-4 text-sm font-semibold text-white">Posições Abertas</h3>
                {positions.length === 0 ? (
                    <p className="py-8 text-center text-sm text-slate-500">
                        Nenhuma posição aberta no momento.
                    </p>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full text-left text-sm">
                            <thead>
                                <tr className="border-b border-border text-xs text-slate-500">
                                    <th className="pb-3 pr-4">Ticket</th>
                                    <th className="pb-3 pr-4">Símbolo</th>
                                    <th className="pb-3 pr-4">Tipo</th>
                                    <th className="pb-3 pr-4">Volume</th>
                                    <th className="pb-3 pr-4">Preço</th>
                                    <th className="pb-3 pr-4">SL</th>
                                    <th className="pb-3 pr-4">TP</th>
                                    <th className="pb-3 text-right">Lucro</th>
                                </tr>
                            </thead>
                            <tbody>
                                {positions.map((pos) => (
                                    <tr key={pos.ticket} className="border-b border-border/50">
                                        <td className="py-3 pr-4 font-mono text-xs text-slate-400">
                                            {pos.ticket}
                                        </td>
                                        <td className="py-3 pr-4 font-medium text-white">{pos.symbol}</td>
                                        <td className="py-3 pr-4">
                                            <span className={`rounded px-2 py-0.5 text-xs font-medium ${pos.type === 'BUY'
                                                    ? 'bg-emerald-500/15 text-emerald-400'
                                                    : 'bg-red-500/15 text-red-400'
                                                }`}>
                                                {pos.type}
                                            </span>
                                        </td>
                                        <td className="py-3 pr-4 text-slate-300">{pos.volume}</td>
                                        <td className="py-3 pr-4 font-mono text-slate-300">{pos.price_open}</td>
                                        <td className="py-3 pr-4 font-mono text-slate-400">{pos.sl || '—'}</td>
                                        <td className="py-3 pr-4 font-mono text-slate-400">{pos.tp || '—'}</td>
                                        <td className={`py-3 text-right font-mono font-medium ${pos.profit >= 0 ? 'text-emerald-400' : 'text-red-400'
                                            }`}>
                                            ${pos.profit.toFixed(2)}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                            <tfoot>
                                <tr>
                                    <td colSpan={7} className="pt-3 text-right text-xs text-slate-500">
                                        Total:
                                    </td>
                                    <td className={`pt-3 text-right font-mono font-bold ${totalProfit >= 0 ? 'text-emerald-400' : 'text-red-400'
                                        }`}>
                                        ${totalProfit.toFixed(2)}
                                    </td>
                                </tr>
                            </tfoot>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}

function StatCard({
    label,
    value,
    icon: Icon,
    color,
}: {
    label: string;
    value: string;
    icon: React.ElementType;
    color: string;
}) {
    const colorMap: Record<string, string> = {
        brand: 'bg-brand-500/10 text-brand-400',
        purple: 'bg-purple-500/10 text-purple-400',
        emerald: 'bg-emerald-500/10 text-emerald-400',
        red: 'bg-red-500/10 text-red-400',
        amber: 'bg-amber-500/10 text-amber-400',
    };

    return (
        <div className="card">
            <div className="flex items-center justify-between">
                <div>
                    <p className="text-xs text-slate-500">{label}</p>
                    <p className="mt-1 text-xl font-bold text-white">{value}</p>
                </div>
                <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${colorMap[color]}`}>
                    <Icon className="h-5 w-5" />
                </div>
            </div>
        </div>
    );
}
