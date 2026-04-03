"""
Oracle Pro — Teste de Conexão MT5
Executado pelo dashboard para validar credenciais.
Retorna JSON para stdout.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config.config import load_settings


def test_connection(broker_profile: str = None) -> dict:
    """Tenta conectar ao MT5 e retorna status detalhado."""
    result = {
        "success": False,
        "account": None,
        "server": None,
        "broker": None,
        "balance": None,
        "currency": None,
        "leverage": None,
        "trade_allowed": None,
        "terminal_connected": None,
        "terminal_path": None,
        "symbols_total": None,
        "error": None,
    }

    try:
        import MetaTrader5 as mt5

        settings = load_settings()

        # Determinar credenciais: perfil de broker ou mt5 padrão
        if broker_profile and hasattr(settings, "broker_profiles") and settings.broker_profiles:
            profiles = settings.broker_profiles.profiles or {}
            profile = profiles.get(broker_profile)
            if not profile:
                result["error"] = f"Perfil '{broker_profile}' não encontrado em broker_profiles."
                return result
            mt5_path = profile.path or settings.mt5.path
            mt5_login = profile.account
            mt5_password = profile.password
            mt5_server = profile.server
            mt5_timeout = profile.timeout_ms or settings.mt5.timeout_ms
            result["profile"] = broker_profile
        else:
            mt5_path = settings.mt5.path
            mt5_login = settings.mt5.account
            mt5_password = settings.mt5.password
            mt5_server = settings.mt5.server
            mt5_timeout = settings.mt5.timeout_ms

        # Inicializar terminal
        init_ok = mt5.initialize(
            path=mt5_path,
            login=mt5_login,
            password=mt5_password,
            server=mt5_server,
            timeout=mt5_timeout,
        )

        if not init_ok:
            error = mt5.last_error()
            result["error"] = f"Código {error[0]}: {error[1]}"

            # Dicas para erros comuns
            code = error[0]
            if code == -6:
                result["error"] += " | Verifique: conta, senha e servidor estão corretos?"
            elif code == -2:
                result["error"] += " | Terminal MT5 não encontrado no caminho especificado."
            elif code == -3:
                result["error"] += " | Não foi possível conectar ao servidor. Verifique sua internet."

            mt5.shutdown()
            return result

        # Informações da conta
        account = mt5.account_info()
        if account:
            result["success"] = True
            result["account"] = account.login
            result["server"] = account.server
            result["broker"] = account.company
            result["balance"] = round(account.balance, 2)
            result["currency"] = account.currency
            result["leverage"] = f"1:{account.leverage}"
            result["trade_allowed"] = account.trade_allowed

        # Informações do terminal
        terminal = mt5.terminal_info()
        if terminal:
            result["terminal_connected"] = terminal.connected
            result["terminal_path"] = terminal.path
            result["symbols_total"] = mt5.symbols_total()

        mt5.shutdown()

    except ImportError:
        result["error"] = "Biblioteca MetaTrader5 não instalada. Execute: pip install MetaTrader5"
    except Exception as exc:
        result["error"] = str(exc)

    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--broker", type=str, default=None, help="Broker profile name")
    args = parser.parse_args()
    output = test_connection(broker_profile=args.broker)
    print(json.dumps(output, ensure_ascii=False))
