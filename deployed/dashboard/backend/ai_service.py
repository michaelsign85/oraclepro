import json

from google import genai
from google.genai.types import HttpOptions

import config

client = (
    genai.Client(api_key=config.GEMINI_API_KEY, http_options=HttpOptions(timeout=20_000))
    if config.GEMINI_API_KEY else None
)

price_history = []

def get_ai_decision(new_tick, strategy: str):
    """
    Analisa o histórico de preços e obtém uma decisão de trading (BUY, SELL, WAIT) da IA Gemini.
    """
    global price_history
    if client is None:
        return {"decision": "WAIT"}
    # Mantém um histórico dos últimos 50 preços
    if new_tick.get('price'):
        price_history.append(new_tick['price'])
        if len(price_history) > 50:
            price_history.pop(0)
    else:
        # Se não houver preço no tick, não há o que analisar
        return {"decision": "WAIT"}

    prompt = f"""
    Você é um trader especialista chamado Oracle AI. Sua tarefa é analisar a série de preços do ativo {new_tick['symbol']} e decidir a próxima ação com base na seguinte estratégia: {strategy.upper()}.
    - Se a estratégia for CONSERVADORA, só opere em sinais de altíssima probabilidade.
    - Se a estratégia for MODERADA, procure sinais claros com um balanço de risco/recompensa.
    - Se a estratégia for AGRESIVA, você pode assumir mais riscos em sinais promissores.

    Série de preços (do mais antigo para o mais recente): {price_history}
    Último preço: {new_tick['price']}

    Responda APENAS com um objeto JSON válido com a seguinte estrutura:
    {{
      "decision": "BUY" | "SELL" | "WAIT"
    }}
    """
    try:
        response = client.models.generate_content(model=config.GEMINI_MODEL, contents=prompt)
        # Limpeza defensiva do output para garantir que seja um JSON válido
        cleaned_text = response.text.strip().replace("`", "").replace("json", "")
        decision_json = json.loads(cleaned_text)
        return decision_json
    except Exception as e:
        print(f"Erro ao obter decisão da IA: {e}")
        # Em caso de erro com a API, a decisão padrão e segura é esperar
        return {"decision": "WAIT"}
