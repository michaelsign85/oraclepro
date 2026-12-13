# Oracle Pro — Guia histórico do frontend Next.js

Este guia descreve a arquitetura anterior com Vercel e uma VPS Windows. Para o painel em uso e a operação do MT5, consulte o [guia da Hostinger](../docs/operacao-hostinger.md).

## Arquitetura

```
┌─────────────────────┐     ┌──────────────────┐     ┌─────────────┐
│   Vercel (Frontend)  │────▶│  VPS Windows     │     │  Supabase   │
│   Next.js + Auth     │     │  MT5 + Python    │     │  Auth + DB  │
│   web/               │     │  Node API        │     │  Licenças   │
└─────────────────────┘     └──────────────────┘     └─────────────┘
        │                           │                       │
        └───────────────────────────┴───────────────────────┘
                        Supabase JWT
```

## Passo a passo

### 1. Configurar Supabase

1. Acesse [supabase.com](https://supabase.com) e abra seu projeto
2. Vá em **SQL Editor** e execute o conteúdo de `web/supabase/schema.sql`
3. Em **Authentication > Providers**, habilite:
   - Email (já habilitado por padrão)
   - Google (opcional, configure OAuth credentials)
4. Copie as credenciais em **Settings > API**:
   - `Project URL` → NEXT_PUBLIC_SUPABASE_URL
   - `anon public key` → NEXT_PUBLIC_SUPABASE_ANON_KEY
   - `service_role key` → SUPABASE_SERVICE_KEY (apenas no server.js da VPS)

### 2. Deploy do Frontend (Vercel)

1. Crie um repositório no GitHub (privado)
2. Push do código
3. Em [vercel.com](https://vercel.com):
   - Import o repositório
   - **Root Directory**: `web`
   - **Framework**: Next.js (autodetectado)
   - **Environment Variables**:
     ```
     NEXT_PUBLIC_SUPABASE_URL=https://SEU_PROJETO.supabase.co
     NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
     NEXT_PUBLIC_API_URL=https://SEU_VPS_IP:3000
     ```
4. Deploy automático a cada push na `main`

### 3. Configurar VPS Windows

#### Requisitos:
- Windows Server 2019+ ou Windows 10/11
- 4GB RAM mínimo (8GB recomendado)
- MetaTrader 5 instalado

#### Instalação:

```powershell
# 1. Instalar Node.js (via nvm-windows ou direto)
# Download: https://nodejs.org/

# 2. Instalar Python 3.10+
# Download: https://python.org/

# 3. Clonar repositório
git clone https://github.com/SEU_USUARIO/oracle-pro.git
cd oracle-pro

# 4. Instalar dependências Node
npm install

# 5. Instalar dependências Python
pip install -r requirements.txt

# 6. Configurar variáveis de ambiente
# Criar arquivo .env na raiz (ou configurar no Windows)
```

#### Arquivo `.env` na VPS:

```env
SUPABASE_URL=https://SEU_PROJETO.supabase.co
SUPABASE_SERVICE_KEY=eyJ...service_role_key...
ALLOWED_ORIGINS=https://seu-app.vercel.app
```

#### Iniciar servidor:

```powershell
# API (porta 3000)
node dashboard/server.js

# Bot de trading
python main.py
```

#### Manter rodando (PM2 ou NSSM):

```powershell
# Opção 1: PM2 (recomendado)
npm install -g pm2
pm2 start dashboard/server.js --name oracle-api
pm2 start "python main.py" --name oracle-bot --interpreter none
pm2 startup
pm2 save

# Opção 2: NSSM (Windows Service)
# Download: https://nssm.cc/
nssm install OracleAPI "node" "D:\oracle-pro\dashboard\server.js"
nssm install OracleBot "python" "D:\oracle-pro\main.py"
```

### 4. Configurar HTTPS na VPS (Importante!)

O Vercel só aceita chamar APIs via HTTPS. Opções:

```powershell
# Opção A: Cloudflare Tunnel (mais fácil, grátis)
# 1. Instale cloudflared: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/
# 2. Configure tunnel para localhost:3000
cloudflared tunnel --url http://localhost:3000

# Opção B: Nginx Reverse Proxy + Let's Encrypt
# (mais complexo, mas dá domínio customizado)
```

### 5. Gerenciar Licenças

Para criar uma licença para um usuário:

```sql
-- No SQL Editor do Supabase
INSERT INTO public.licenses (user_id, plan, expires_at, max_symbols)
VALUES (
    'UUID_DO_USUARIO',  -- copie do Auth > Users
    'pro',
    now() + interval '30 days',
    10
);
```

Para dar trial automático a novos usuários, descomente o trigger no `schema.sql`.

### 6. Checklist de Segurança

- [ ] HTTPS habilitado na VPS (Cloudflare Tunnel ou certificado)
- [ ] `ALLOWED_ORIGINS` configurado (não usar `*` em produção)
- [ ] `SUPABASE_SERVICE_KEY` apenas na VPS (nunca no frontend!)
- [ ] Repository no GitHub privado
- [ ] Credenciais MT5 no `settings.json` (não commitar!)
- [ ] Adicione `settings.json` ao `.gitignore`
- [ ] Backup automático de `settings.json` já está funcionando

### 7. .gitignore recomendado

```gitignore
# Secrets
config/settings.json
config/settings.json.bak.*
.env
.env.local

# Dependencies
node_modules/
web/node_modules/
web/.next/

# Models (grandes demais para git)
models/*.h5
models/*.keras

# Logs
logs/
*.log

# Python
__pycache__/
*.pyc
.venv/
```

## Custo estimado mensal

| Serviço | Plano | Custo |
|---------|-------|-------|
| Vercel | Free (hobby) | $0 |
| Supabase | Free (até 50k MAU) | $0 |
| VPS Windows | Contabo VPS S (4GB) | ~€6/mês |
| Domínio (opcional) | .com | ~$12/ano |
| **Total** | | **~€6/mês** |
