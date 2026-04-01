import { redirect } from 'next/navigation';
import { createServerSupabase } from '@/lib/supabase/server';
import { Sidebar } from '@/components/dashboard/sidebar';
import { Header } from '@/components/dashboard/header';

export default async function DashboardLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    const supabase = createServerSupabase();
    const { data: { user } } = await supabase.auth.getUser();

    if (!user) {
        redirect('/login');
    }

    // Check license
    const { data: license } = await supabase
        .from('licenses')
        .select('*')
        .eq('user_id', user.id)
        .eq('active', true)
        .gte('expires_at', new Date().toISOString())
        .single();

    const userInfo = {
        id: user.id,
        email: user.email ?? '',
        name: user.user_metadata?.full_name ?? user.email?.split('@')[0] ?? '',
        hasLicense: !!license,
        plan: license?.plan ?? null,
        expiresAt: license?.expires_at ?? null,
    };

    return (
        <div className="flex min-h-screen">
            <Sidebar user={userInfo} />
            <div className="flex flex-1 flex-col pl-64">
                <Header user={userInfo} />
                <main className="flex-1 p-6">
                    {!userInfo.hasLicense ? (
                        <div className="card mb-6 border-amber-500/30 bg-amber-500/5">
                            <div className="flex items-center gap-3">
                                <span className="text-2xl">⚠️</span>
                                <div>
                                    <h3 className="font-semibold text-amber-400">Licença não encontrada</h3>
                                    <p className="text-sm text-slate-400">
                                        Você precisa de uma licença ativa para usar o Oracle Pro.
                                        Entre em contato para adquirir uma licença.
                                    </p>
                                </div>
                            </div>
                        </div>
                    ) : null}
                    {children}
                </main>
            </div>
        </div>
    );
}
