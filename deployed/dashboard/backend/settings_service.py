# --- Ficheiro: settings_service.py ---
from supabase import create_client, Client
import config

# Cria um cliente Supabase SEPARADO com a chave de serviço (admin)
# Este cliente ignora o RLS e é usado apenas para operações do servidor.
supabase_service: Client = create_client(config.SUPABASE_URL, config.SUPABASE_SERVICE_KEY)

def create_default_settings(user_id: str):
    """Cria uma entrada de configurações default para um novo utilizador."""
    try:
        # Usamos o cliente de serviço para inserir, pois ele tem permissão.
        response = (
            supabase_service.table('user_settings')
            .upsert({'user_id': user_id}, on_conflict='user_id', ignore_duplicates=True)
            .execute()
        )
        return response.data
    except Exception as e:
        print(f"Erro ao criar configurações default: {e}")
        raise e

def get_user_settings(user_id: str):
    """Obtém as configurações de um utilizador."""
    try:
        # Usamos o cliente de serviço para ler os dados de qualquer usuário.
        response = supabase_service.table('user_settings').select('*').eq('user_id', user_id).single().execute()
        return response.data
    except Exception as e:
        print(f"Erro ao obter configurações: {e}")
        raise e

def update_user_settings(user_id: str, settings_data: dict):
    """Atualiza as configurações de um utilizador."""
    try:
        settings_data.pop('user_id', None)  
        # Usamos o cliente de serviço para atualizar os dados de qualquer usuário.
        response = supabase_service.table('user_settings').update(settings_data).eq('user_id', user_id).execute()
        return response.data
    except Exception as e:
        print(f"Erro ao atualizar configurações: {e}")
        raise e
