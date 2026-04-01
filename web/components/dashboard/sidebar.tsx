'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
    LayoutDashboard,
    Settings,
    FileText,
    BarChart3,
    Play,
    TrendingUp,
    Crown,
} from 'lucide-react';

type UserInfo = {
    id: string;
    email: string;
    name: string;
    hasLicense: boolean;
    plan: string | null;
    expiresAt: string | null;
};

const navItems = [
    { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { href: '/dashboard/positions', label: 'Posições', icon: BarChart3 },
    { href: '/dashboard/settings', label: 'Configurações', icon: Settings },
    { href: '/dashboard/logs', label: 'Logs', icon: FileText },
    { href: '/dashboard/control', label: 'Controle', icon: Play },
];

export function Sidebar({ user }: { user: UserInfo }) {
    const pathname = usePathname();

    return (
        <aside className="fixed left-0 top-0 z-30 flex h-screen w-64 flex-col border-r border-border bg-surface-secondary">
            {/* Logo */}
            <div className="flex h-16 items-center gap-3 border-b border-border px-5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600">
                    <TrendingUp className="h-5 w-5 text-white" />
                </div>
                <div>
                    <h1 className="text-sm font-bold text-white">Oracle Pro</h1>
                    <p className="text-xs text-slate-500">v1.0</p>
                </div>
            </div>

            {/* Navigation */}
            <nav className="flex-1 space-y-1 p-3">
                {navItems.map((item) => {
                    const isActive =
                        item.href === '/dashboard'
                            ? pathname === '/dashboard'
                            : pathname.startsWith(item.href);
                    const Icon = item.icon;

                    return (
                        <Link
                            key={item.href}
                            href={item.href}
                            className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${isActive
                                    ? 'bg-brand-600/15 text-brand-400'
                                    : 'text-slate-400 hover:bg-surface-card hover:text-white'
                                }`}
                        >
                            <Icon className="h-4 w-4" />
                            {item.label}
                        </Link>
                    );
                })}
            </nav>

            {/* License badge */}
            <div className="border-t border-border p-4">
                <div className="rounded-lg bg-surface-card px-3 py-2.5">
                    <div className="flex items-center gap-2">
                        <Crown className={`h-4 w-4 ${user.hasLicense ? 'text-amber-400' : 'text-slate-600'}`} />
                        <span className="text-xs font-medium text-slate-300">
                            {user.hasLicense ? (user.plan ?? 'Pro') : 'Sem licença'}
                        </span>
                    </div>
                    {user.expiresAt && (
                        <p className="mt-1 text-xs text-slate-500">
                            Expira: {new Date(user.expiresAt).toLocaleDateString('pt-BR')}
                        </p>
                    )}
                </div>
            </div>
        </aside>
    );
}
