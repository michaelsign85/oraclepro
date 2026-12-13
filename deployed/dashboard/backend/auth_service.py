# Ficheiro: backend/auth_service.py (VERSÃO REAL E FUNCIONAL)

import httpx
from supabase import create_client, Client
import config
from settings_service import create_default_settings

# Este cliente usa a chave pública (anon) e é seguro para operações
# de autenticação que vêm do frontend.
supabase_anon: Client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)

def create_user(email, password):
    """Cria um usuário na tabela 'auth.users' do Supabase."""
    try:
        response = create_client(config.SUPABASE_URL, config.SUPABASE_KEY).auth.sign_up(
            {"email": email, "password": password}
        )
        # Se o usuário for criado com sucesso, imediatamente cria suas configurações default
        if response.user:
            create_default_settings(response.user.id)
        return response
    except Exception as e:
        # Se o usuário já existe, o Supabase retorna um erro que podemos mostrar
        raise e

def sign_in_user(email, password):
    """Autentica um usuário usando o Supabase."""
    client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
    return client.auth.sign_in_with_password({"email": email, "password": password})


def get_authenticated_user(access_token):
    if not isinstance(access_token, str) or not access_token:
        return None
    try:
        response = supabase_anon.auth.get_user(access_token)
    except Exception:
        return None
    return response.user if response else None


def set_user_password(access_token, password):
    response = httpx.put(
        f"{config.SUPABASE_URL.rstrip('/')}/auth/v1/user",
        headers={"apikey": config.SUPABASE_KEY, "Authorization": f"Bearer {access_token}"},
        json={"password": password},
        timeout=10,
    )
    response.raise_for_status()
