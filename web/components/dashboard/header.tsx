'use client';

import { createClient } from '@/lib/supabase/client';
import { useRouter } from 'next/navigation';
import { LogOut, User } from 'lucide-react';
import { useState } from 'react';

type UserInfo = {
    id: string;
    email: string;
    name: string;
    hasLicense: boolean;
    plan: string | null;
    expiresAt: string | null;
};

export function Header({ user }: { user: UserInfo }) {
    const router = useRouter();
    const supabase = createClient();
    const [menuOpen, setMenuOpen] = useState(false);

    async function handleLogout() {
        await supabase.auth.signOut();
        router.push('/login');
        router.refresh();
    }

    return (
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-border bg-surface-secondary/80 px-6 backdrop-blur-sm">
            <h2 className="text-lg font-semibold text-white">Dashboard</h2>

            <div className="relative">
                <button
                    onClick={() => setMenuOpen(!menuOpen)}
                    className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-slate-300 transition-colors hover:bg-surface-card"
                >
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-600/20">
                        <User className="h-4 w-4 text-brand-400" />
                    </div>
                    <span className="max-w-[150px] truncate">{user.name}</span>
                </button>

                {menuOpen && (
                    <>
                        <div className="fixed inset-0 z-40" onClick={() => setMenuOpen(false)} />
                        <div className="absolute right-0 top-full z-50 mt-1 w-56 rounded-lg border border-border bg-surface-card py-1 shadow-xl">
                            <div className="border-b border-border px-4 py-3">
                                <p className="text-sm font-medium text-white">{user.name}</p>
                                <p className="text-xs text-slate-500">{user.email}</p>
                            </div>
                            <button
                                onClick={handleLogout}
                                className="flex w-full items-center gap-2 px-4 py-2.5 text-sm text-red-400 hover:bg-red-500/10"
                            >
                                <LogOut className="h-4 w-4" />
                                Sair
                            </button>
                        </div>
                    </>
                )}
            </div>
        </header>
    );
}
