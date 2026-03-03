# Oracle Pro — Configuração do n8n + WhatsApp (Evolution API)

## 1. Instalar o n8n

```bash
# Via npm (global)
npm install -g n8n

# OU via Docker (recomendado)
docker run -d --name n8n \
  -p 5678:5678 \
  -e N8N_BASIC_AUTH_ACTIVE=true \
  -e N8N_BASIC_AUTH_USER=admin \
  -e N8N_BASIC_AUTH_PASSWORD=oraclepro2026 \
  -e EVOLUTION_API_URL=https://evolution.seudominio.com \
  -e EVOLUTION_INSTANCE=oracle-bot \
  -e EVOLUTION_API_KEY=SUA_API_KEY_AQUI \
  -e WHATSAPP_NUMBER=5511999999999 \
  -v n8n_data:/home/node/.n8n \
  n8nio/n8n
```

> Se já tem o n8n rodando (ex: Easypanel), adicione as 4 variáveis de ambiente no painel.

---

## 2. Importar o Workflow

1. Abra o n8n no navegador
2. Clique em **"..."** (menu) → **"Import from File"**
3. Selecione: `n8n/workflow_oracle_pro.json`
4. O workflow aparecerá com todos os nós configurados

---

## 3. Configurar a Evolution API

### 3.1 O que é a Evolution API?
É uma API open-source para WhatsApp que permite enviar/receber mensagens programaticamente.

### 3.2 Pré-requisitos
- Evolution API instalada e rodando (Docker, VPS, ou cloud)
- Uma instância WhatsApp conectada (QR Code escaneado)
- API Key da instância

### 3.3 Variáveis de Ambiente no n8n

Adicione estas 4 variáveis nas configurações do n8n:

| Variável | Descrição | Exemplo |
|----------|-----------|---------|
| `EVOLUTION_API_URL` | URL base da sua Evolution API | `https://evolution.seudominio.com` |
| `EVOLUTION_INSTANCE` | Nome da instância WhatsApp | `oracle-bot` |
| `EVOLUTION_API_KEY` | API Key da instância | `B6D711FCDE4D4FD5A09E0...` |
| `WHATSAPP_NUMBER` | Número de destino (com DDI, sem +) | `5511999999999` |

#### No Easypanel:
1. Acesse o painel do Easypanel
2. Clique no serviço do n8n
3. Vá em **Environment** (variáveis de ambiente)
4. Adicione as 4 variáveis acima
5. Salve e reinicie o serviço

#### Se usa Docker diretamente:
```bash
docker run -d --name n8n \
  -e EVOLUTION_API_URL=https://evolution.seudominio.com \
  -e EVOLUTION_INSTANCE=oracle-bot \
  -e EVOLUTION_API_KEY=sua_key_aqui \
  -e WHATSAPP_NUMBER=5511999999999 \
  ... (demais flags) ...
  n8nio/n8n
```

---

## 4. Fluxo do Workflow

```
┌───────────┐     ┌────────────┐
│  Webhook   │────►│  SIGNAL?   │──► Formatar Sinal ──► WhatsApp - Sinal
│ /trading-  │     ├────────────┤
│    bot     │────►│  ORDER?    │──► Formatar Ordem ──► WhatsApp - Ordem
│            │     ├────────────┤
│  (POST)    │────►│ RISK_ALERT?│──► Formatar Risco ──► WhatsApp - Risco
│            │     ├────────────┤
│            │────►│ HEARTBEAT? │──┬─► Formatar Heartbeat ─► WhatsApp - Heartbeat
│            │     │            │  └─► Heartbeat OK (silêncio)
│            │     ├────────────┤
│            │────►│  ERROR?    │──► Formatar Erro ──► WhatsApp - Erro
└───────────┘     └────────────┘
```

Cada nó **WhatsApp** é um HTTP Request que faz POST para:
```
{EVOLUTION_API_URL}/message/sendText/{EVOLUTION_INSTANCE}
```

Com header `apikey` e body `{ number, text }`.

---

## 5. Testar

Depois de importar e configurar, teste manualmente:

### Via curl:
```bash
curl -X POST https://automacao-n8n.aeyt54.easypanel.host/webhook/trading-bot \
  -H "Content-Type: application/json" \
  -d '{
    "event": "ORDER",
    "timestamp": "2026-03-03T12:00:00",
    "data": {
      "ticket": 12345,
      "symbol": "XAUUSD",
      "direction": "BUY",
      "volume": 0.1,
      "price": 2045.50,
      "sl": 2040.00,
      "tp": 2055.00,
      "success": true,
      "comment": "Teste manual"
    }
  }'
```

### Via Dashboard:
Na aba **Orquestração**, clique no botão **🔗 Testar Webhook**.

Você deve receber uma mensagem formatada no seu WhatsApp.

---

## 6. Ativar o Workflow

**IMPORTANTE**: Depois de configurar tudo, clique em **"Active"** (toggle no canto superior direito do workflow) para que o webhook fique escutando.

A URL de produção será:
```
https://automacao-n8n.aeyt54.easypanel.host/webhook/trading-bot
```

---

## 7. Testar a Evolution API diretamente

Se quiser confirmar que a Evolution está funcionando antes de testar pelo n8n:

```bash
curl -X POST "https://evolution.seudominio.com/message/sendText/oracle-bot" \
  -H "apikey: SUA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "number": "5511999999999",
    "text": "🤖 Oracle Pro: teste de conexão WhatsApp OK!"
  }'
```

---

## Troubleshooting

| Problema | Solução |
|----------|---------|
| Webhook não recebe dados | Verifique se o workflow está **ATIVO** (toggle ON) |
| WhatsApp não envia | Confira as 4 variáveis de ambiente no n8n |
| Erro 401 na Evolution | API Key incorreta ou instância inexistente |
| Erro 404 na Evolution | URL base ou nome da instância errados |
| Mensagem não chega | Verifique se a instância está conectada (QR Code) |
| Número inválido | Use formato DDI+DDD+número sem espaços: `5511999999999` |
