'use client';

import { useEffect, useState } from 'react';
import { RefreshCw, Trash2, Search } from 'lucide-react';

const API_BASE = '/api/backend';

export default function LogsPage() {
    const [logs, setLogs] = useState<string[]>([]);
    const [filter, setFilter] = useState('');
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        fetchLogs();
    }, []);

    async function fetchLogs() {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE}/logs?lines=500`);
            if (res.ok) {
                const data = await res.json();
                setLogs(data.lines ?? []);
            }
        } catch { /* ignore */ }
        setLoading(false);
    }

    async function clearLogs() {
        if (!confirm('Limpar todos os logs?')) return;
        await fetch(`${API_BASE}/logs`, { method: 'DELETE' });
        setLogs([]);
    }

    const filtered = filter
        ? logs.filter((l) => l.toLowerCase().includes(filter.toLowerCase()))
        : logs;

    return (
        <div className="space-y-4">
            <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold text-white">Logs do Sistema</h2>
                <div className="flex items-center gap-2">
                    <button onClick={fetchLogs} className="btn-secondary text-xs" disabled={loading}>
                        <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
                        Atualizar
                    </button>
                    <button onClick={clearLogs} className="btn-secondary text-xs text-red-400 hover:text-red-300">
                        <Trash2 className="h-3.5 w-3.5" />
                        Limpar
                    </button>
                </div>
            </div>

            <div className="relative">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                <input
                    type="text"
                    value={filter}
                    onChange={(e) => setFilter(e.target.value)}
                    placeholder="Filtrar logs..."
                    className="input-field pl-10"
                />
            </div>

            <div className="card max-h-[70vh] overflow-y-auto p-0">
                <pre className="whitespace-pre-wrap p-4 font-mono text-xs leading-5 text-slate-300">
                    {filtered.length > 0
                        ? filtered.join('\n')
                        : 'Nenhum log disponível.'}
                </pre>
            </div>
        </div>
    );
}
