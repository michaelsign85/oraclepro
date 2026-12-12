#!/bin/bash
set -euo pipefail
umask 077

export XAUTHORITY=/state/Xauthority
touch "$XAUTHORITY"
xauth add "$DISPLAY" MIT-MAGIC-COOKIE-1 "$(python -c 'from secrets import token_hex; print(token_hex(16))')"
Xvfb "$DISPLAY" -auth "$XAUTHORITY" -screen 0 1100x740x24 -nolisten tcp &
display_pid=$!
trap 'kill "$display_pid" 2>/dev/null || true' EXIT

mkdir -p /state/mt5
if [[ ! -s /state/mt5/terminal64.exe ]]; then
    cp /pilot/terminal64.exe /state/mt5/terminal64.exe
fi
cp /pilot/terminal-demo.ini /state/mt5/terminal-demo.ini

fluxbox -display "$DISPLAY" > /state/window-manager.log 2>&1 &
if [[ -f /state/enable-vnc-setup ]]; then
    x11vnc -display "$DISPLAY" -auth "$XAUTHORITY" -listen 127.0.0.1 -rfbport 5900 -forever -shared -nopw -quiet > /state/vnc.log 2>&1 &
    /usr/bin/websockify --web=/usr/share/novnc 0.0.0.0:6080 127.0.0.1:5900 >/state/web-vnc.log 2>&1 &
fi

export WINEDLLOVERRIDES='mscoree,mshtml='
if [[ ! -d "$WINEPREFIX/drive_c/windows" ]]; then
    wineboot -u
    wineserver -w
    winecfg -v win11
    wineserver -w
fi

wine /state/mt5/terminal64.exe /portable '/config:Z:\state\mt5\terminal-demo.ini' > /state/terminal-console.log 2>&1 &
terminal_pid=$!
if [[ -f /pilot/run_services.sh ]]; then
    /bin/bash /pilot/run_services.sh &
fi
wait "$terminal_pid"
