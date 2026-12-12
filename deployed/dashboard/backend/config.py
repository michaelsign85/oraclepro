# Ficheiro: backend/config.py (VERSÃO CORRIGIDA E COMPLETA)

import os
from dotenv import load_dotenv

# Carrega as variáveis do ficheiro .env
load_dotenv()

# Lê cada variável de ambiente
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")               # Chave pública 'anon'
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY") # Chave de administrador 'service_role'
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
ORACLE_PUBLIC_ORIGIN = os.getenv("ORACLE_PUBLIC_ORIGIN")
DERIV_APP_ID = os.getenv("DERIV_APP_ID", 1089)          # Usa 1089 como ID padrão
