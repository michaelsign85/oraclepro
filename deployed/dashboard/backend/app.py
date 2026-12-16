import asyncio
import os
import time
from contextlib import aclosing
from threading import Event, Lock

from flask import Flask, jsonify, render_template, request
from flask_socketio import SocketIO, emit

import config
from ai_service import get_ai_decision
from auth_service import get_authenticated_user, set_user_password, sign_in_user
from deriv_service import stream_ticks
from mt5_demo_status import mt5_demo
from lab_view import serve as serve_lab
from lab_monitor import serve as serve_monitor
from capital import serve as serve_capital
from ai_monitor import serve as serve_ai_monitor
from settings_service import create_default_settings, get_user_settings, update_user_settings

app = Flask(__name__, template_folder="templates")
app.register_blueprint(mt5_demo)
socketio = SocketIO(app, async_mode="threading", cors_allowed_origins=config.ORACLE_PUBLIC_ORIGIN)
stream_lock = Lock()
socket_tokens = {}
active_streams = {}
editable_settings = (
    "ai_strategy", "daily_loss_limit", "trading_style", "risk_per_trade", "deriv_api_token"
)


def bearer_token():
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    return token if scheme.lower() == "bearer" else None


def request_user():
    return get_authenticated_user(bearer_token())


def public_settings(settings):
    return {
        **{key: value for key, value in settings.items() if key != "deriv_api_token"},
        "deriv_token_configured": bool(settings.get("deriv_api_token")),
    }


@app.get("/")
def serve_app():
    response = app.make_response(render_template("oracle_dashboard.html",
        risk_available=bool(os.getenv('ORACLE_QUANTLAB_REPORT'))))
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'unsafe-inline'; "
        "base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    )
    return response


@app.get("/ai/monitor")
def model_performance():
    return serve_ai_monitor(request_user() if bearer_token() else None)


@app.get("/risk/capital")
def risk_capital():
    return serve_capital(request_user() if bearer_token() else None)


@app.get("/quantlab/btc")
def quantlab_btc():
    return serve_monitor(request_user() if bearer_token() else None)


@app.get("/quantlab/alerts")
def quantlab_alerts():
    return serve_monitor(request_user() if bearer_token() else None, alerts=True)


@app.get("/research/candidates")
def market_candidates():
    return serve_monitor(request_user() if bearer_token() else None, markets=True)


@app.get("/quantlab/risk")
def quantlab_risk():
    return serve_lab(request_user() if bearer_token() else None)


@app.get("/simulacao")
def serve_simulation():
    return render_template("index.html")


@app.get("/activate")
def activate_account():
    response = app.make_response(render_template("activate.html"))
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
        "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'"
    )
    return response


@app.post("/activate")
def activate_password():
    token = bearer_token()
    user = get_authenticated_user(token)
    if not user:
        return jsonify(error="Convite inválido ou expirado."), 401
    data = request.get_json(silent=True)
    password = data.get("password") if isinstance(data, dict) else None
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        return jsonify(error="Use uma senha de 12 a 128 caracteres."), 400
    try:
        create_default_settings(str(user.id))
        set_user_password(token, password)
    except Exception:
        return jsonify(error="Não foi possível definir a senha."), 400
    return jsonify(ok=True)


@app.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not all(
        isinstance(data.get(key), str) and data[key] for key in ("email", "password")
    ):
        return jsonify(error="Informe e-mail e senha."), 400
    try:
        result = sign_in_user(data["email"], data["password"])
    except Exception:
        return jsonify(error="Não foi possível autenticar o usuário."), 401
    if not result.user or not result.session:
        return jsonify(error="Sessão indisponível."), 401
    try:
        create_default_settings(str(result.user.id))
    except Exception:
        return jsonify(error="Não foi possível inicializar as configurações."), 503
    response = jsonify(id=str(result.user.id), access_token=result.session.access_token)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/settings")
def get_settings_route():
    user = request_user()
    if not user:
        return jsonify(error="Sessão inválida ou expirada."), 401
    try:
        settings = get_user_settings(str(user.id))
    except Exception:
        return jsonify(error="Não foi possível carregar as configurações."), 503
    return jsonify(public_settings(settings))


@app.post("/settings")
def update_settings_route():
    user = request_user()
    if not user:
        return jsonify(error="Sessão inválida ou expirada."), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Configurações inválidas."), 400
    changes = {key: data[key] for key in editable_settings if key in data}
    if not changes:
        return jsonify(error="Nenhuma configuração foi informada."), 400
    if "deriv_api_token" in changes and not isinstance(changes["deriv_api_token"], (str, type(None))):
        return jsonify(error="Chave da Deriv inválida."), 400
    try:
        updated = update_user_settings(str(user.id), changes)
    except Exception:
        return jsonify(error="Não foi possível guardar as configurações."), 503
    if not updated:
        return jsonify(error="Configurações não encontradas."), 404
    return jsonify(public_settings(updated[0]))


@socketio.on("connect")
def handle_connect(auth=None):
    token = auth.get("access_token") if isinstance(auth, dict) else None
    if not get_authenticated_user(token):
        return False
    with stream_lock:
        socket_tokens[request.sid] = token


@socketio.on("start_bot_stream")
def handle_start_stream(data=None):
    sid = request.sid
    with stream_lock:
        token = socket_tokens.get(sid)
    user = get_authenticated_user(token)
    if not user:
        return emit("trade_error", {"message": "Sessão inválida ou expirada."})
    with stream_lock:
        if sid not in socket_tokens or sid in active_streams:
            return
        stop = Event()
        active_streams[sid] = stop
    socketio.start_background_task(run_tick_stream, str(user.id), sid, stop)


@socketio.on("stop_bot_stream")
def handle_stop_stream():
    with stream_lock:
        stop = active_streams.get(request.sid)
        if stop:
            stop.set()


@socketio.on("disconnect")
def handle_disconnect(reason=None):
    with stream_lock:
        socket_tokens.pop(request.sid, None)
        stop = active_streams.get(request.sid)
        if stop:
            stop.set()


def run_tick_stream(user_id, sid, stop):
    async def task():
        settings = get_user_settings(user_id)
        last_analysis = 0.0
        asset = "R_75"
        async with aclosing(stream_ticks(asset)) as ticks:
            while not stop.is_set():
                tick = await asyncio.wait_for(anext(ticks), timeout=15)
                if stop.is_set() or not tick or not tick.get("price"):
                    continue
                socketio.emit("tick_update", tick, room=sid)
                now = time.monotonic()
                if now - last_analysis >= 60 or last_analysis == 0:
                    last_analysis = now
                    decision = get_ai_decision(tick, settings.get("ai_strategy", "Moderada"))
                    if not stop.is_set():
                        action = decision.get("decision", "WAIT")
                        socketio.emit(
                            "ai_decision",
                            {"ai_decision": action, "price": tick["price"]},
                            room=sid,
                        )
                        if action in {"BUY", "SELL"}:
                            price = tick["price"]
                            direction = 1 if action == "BUY" else -1
                            print(
                                f"[MODO SOMBRA] {action} simulada em {asset} a {price}. "
                                f"Stop {price - direction * 10}, alvo {price + direction * 20}."
                            )

    try:
        asyncio.run(task())
    except Exception:
        if not stop.is_set():
            socketio.emit("trade_error", {"message": "Falha no fluxo de preços da Deriv."}, room=sid)
    finally:
        with stream_lock:
            active_streams.pop(sid, None)
        socketio.emit("bot_stopped", room=sid)


if __name__ == "__main__":
    socketio.run(app, host="127.0.0.1", port=5000, allow_unsafe_werkzeug=True)
