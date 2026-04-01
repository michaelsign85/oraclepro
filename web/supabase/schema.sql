-- =============================================
-- Oracle Pro — Supabase Schema
-- Execute no SQL Editor do Supabase Dashboard
-- =============================================

-- 1. Tabela de Licenças
CREATE TABLE public.licenses (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    plan TEXT NOT NULL DEFAULT 'pro' CHECK (plan IN ('trial', 'pro', 'enterprise')),
    active BOOLEAN NOT NULL DEFAULT true,
    starts_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    max_symbols INTEGER NOT NULL DEFAULT 6,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Index para busca rápida por user_id
CREATE INDEX idx_licenses_user_id ON public.licenses(user_id);
CREATE INDEX idx_licenses_active ON public.licenses(active, expires_at);

-- 2. Tabela de Perfis (sincronizada com auth.users)
CREATE TABLE public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT,
    email TEXT,
    avatar_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. Row Level Security (RLS)
ALTER TABLE public.licenses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

-- Usuário só vê sua própria licença
CREATE POLICY "Users can view own licenses"
    ON public.licenses FOR SELECT
    USING (auth.uid() = user_id);

-- Apenas service_role pode inserir/atualizar licenças (admin)
CREATE POLICY "Service role manages licenses"
    ON public.licenses FOR ALL
    USING (auth.role() = 'service_role');

-- Perfil: usuário vê o próprio
CREATE POLICY "Users can view own profile"
    ON public.profiles FOR SELECT
    USING (auth.uid() = id);

CREATE POLICY "Users can update own profile"
    ON public.profiles FOR UPDATE
    USING (auth.uid() = id);

-- 4. Trigger para criar perfil automaticamente ao registrar
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS trigger AS $$
BEGIN
    INSERT INTO public.profiles (id, full_name, email, avatar_url)
    VALUES (
        NEW.id,
        NEW.raw_user_meta_data->>'full_name',
        NEW.email,
        NEW.raw_user_meta_data->>'avatar_url'
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE OR REPLACE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- 5. Trigger para atualizar updated_at automaticamente
CREATE OR REPLACE FUNCTION public.update_updated_at()
RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER licenses_updated_at
    BEFORE UPDATE ON public.licenses
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at();

-- 6. Função para verificar licença ativa (usada pela API)
CREATE OR REPLACE FUNCTION public.check_license(p_user_id UUID)
RETURNS TABLE(has_license BOOLEAN, plan TEXT, expires_at TIMESTAMPTZ) AS $$
BEGIN
    RETURN QUERY
    SELECT
        true AS has_license,
        l.plan,
        l.expires_at
    FROM public.licenses l
    WHERE l.user_id = p_user_id
        AND l.active = true
        AND l.expires_at > now()
    ORDER BY l.expires_at DESC
    LIMIT 1;

    -- Se não achou, retorna false
    IF NOT FOUND THEN
        RETURN QUERY SELECT false, null::text, null::timestamptz;
    END IF;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 7. Inserir licença trial de 7 dias para novos usuários (opcional)
-- Descomente se quiser trial automático:
--
-- CREATE OR REPLACE FUNCTION public.create_trial_license()
-- RETURNS trigger AS $$
-- BEGIN
--     INSERT INTO public.licenses (user_id, plan, expires_at, max_symbols)
--     VALUES (NEW.id, 'trial', now() + interval '7 days', 3);
--     RETURN NEW;
-- END;
-- $$ LANGUAGE plpgsql SECURITY DEFINER;
--
-- CREATE TRIGGER on_new_user_trial
--     AFTER INSERT ON auth.users
--     FOR EACH ROW EXECUTE FUNCTION public.create_trial_license();
