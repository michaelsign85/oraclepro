import { createBrowserClient } from '@supabase/ssr';

let _client: ReturnType<typeof createBrowserClient> | null = null;

export function createClient() {
    if (_client) return _client;

    const url = process.env.NEXT_PUBLIC_SUPABASE_URL ?? '';
    const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? '';

    // During SSR/build, env vars may be missing — use placeholder
    if (!url || !key) {
        if (typeof window === 'undefined') {
            return createBrowserClient('https://placeholder.supabase.co', 'placeholder');
        }
        throw new Error(
            'Missing NEXT_PUBLIC_SUPABASE_URL or NEXT_PUBLIC_SUPABASE_ANON_KEY.'
        );
    }

    _client = createBrowserClient(url, key);
    return _client;
}
