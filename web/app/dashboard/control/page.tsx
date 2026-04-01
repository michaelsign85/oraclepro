'use client';

import { useState } from 'react';
import { Play, Square, Cpu, CheckCircle, XCircle, Loader2 } from 'lucide-react';

const API_BASE = '/api/backend';

export default function ControlPage() {
    const [starting, setStarting] = useState(false);
    const [stopping, setStopping] = useState(false);
    const [training, setTraining] = useState(false);
    const [message, setMessage] = useState('');

    async function startBot() {
        setStarting(true);
        setMessage('');
        try {
            const res = await fetch(`${API_BASE}/start-bot`, { method: 'POST' });
            const data = await res.json();
            setMessage(data.message ?? 'Bot iniciado!');
        } catch {
            setMessage('Erro ao iniciar o bot.');
        }
        setStarting(false);
    }

    async function stopBot() {
        setStopping(true);
        setMessage('');
        try {
            const res = await fetch(`${API_BASE}/stop-bot`, { method: 'POST' });
            const data = await res.json();
            setMessage(data.message ?? 'Bot parado!');
        } catch {
            setMessage('Erro ao parar o bot.');
        }
        setStopping(false);
    }

    async function trainModel() {
        setTraining(true);
        setMessage('');
        try {
            const res = await fetch(`${API_BASE}/train-model`, { method: 'POST' });
            const data = await res.json();
            setMessage(data.message ?? 'Treinamento iniciado!');
        } catch {
            setMessage('Erro ao iniciar treinamento.');
        }
        setTraining(false);
    }

    return (
        <div className="space-y-6">
            <h2 className="text-lg font-semibold text-white">Controle do Bot</h2>

            <div className="grid gap-4 sm:grid-cols-3">
                <div className="card flex flex-col items-center gap-4 text-center">
                    <div className="flex h-14 w-14 items-center justify-center rounded-full bg-emerald-500/10">
                        <Play className="h-6 w-6 text-emerald-400" />
                    </div>
                    <div>
                        <h3 className="font-medium text-white">Iniciar Bot</h3>
                        <p className="mt-1 text-xs text-slate-400">Inicia o engine de trading</p>
                    </div>
                    <button onClick={startBot} disabled={starting} className="btn-primary w-full">
                        {starting ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Iniciar'}
                    </button>
                </div>

                <div className="card flex flex-col items-center gap-4 text-center">
                    <div className="flex h-14 w-14 items-center justify-center rounded-full bg-red-500/10">
                        <Square className="h-6 w-6 text-red-400" />
                    </div>
                    <div>
                        <h3 className="font-medium text-white">Parar Bot</h3>
                        <p className="mt-1 text-xs text-slate-400">Para todas as operações</p>
                    </div>
                    <button onClick={stopBot} disabled={stopping} className="btn-secondary w-full text-red-400 hover:text-red-300">
                        {stopping ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Parar'}
                    </button>
                </div>

                <div className="card flex flex-col items-center gap-4 text-center">
                    <div className="flex h-14 w-14 items-center justify-center rounded-full bg-purple-500/10">
                        <Cpu className="h-6 w-6 text-purple-400" />
                    </div>
                    <div>
                        <h3 className="font-medium text-white">Treinar Modelo</h3>
                        <p className="mt-1 text-xs text-slate-400">Retreina o modelo LSTM</p>
                    </div>
                    <button onClick={trainModel} disabled={training} className="btn-secondary w-full">
                        {training ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Treinar'}
                    </button>
                </div>
            </div>

            {message && (
                <div className="card border-brand-500/30 bg-brand-500/5">
                    <p className="text-sm text-slate-300">{message}</p>
                </div>
            )}
        </div>
    );
}
