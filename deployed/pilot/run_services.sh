#!/bin/bash
set -euo pipefail

# Let MT5 finish loading its saved session before Python attaches via IPC.
sleep 18

(
    while true; do
        wine /opt/winpy/python.exe -u 'Z:\pilot\win_bridge.py' || true
        sleep 5
    done
) &
bridge_pid=$!
publisher_pid=
if [[ -d /state/dashboard-feed ]]; then
    (
        while true; do
            python -B /pilot/publish_dashboard.py || true
            sleep 5
        done
    ) &
    publisher_pid=$!
fi
control_pid=
if [[ -f /pilot/demo_control.py && -d /state/dashboard-feed ]]; then
    (
        while true; do
            python -B /pilot/demo_control.py || true
            sleep 5
        done
    ) &
    control_pid=$!
fi
trap 'kill "$bridge_pid" ${publisher_pid:+"$publisher_pid"} ${control_pid:+"$control_pid"} 2>/dev/null || true' EXIT

while true; do
    if [[ -f /state/enable-oracle-soak ]]; then
        (cd /pilot/engine && python -B soak.py) || true
    fi
    sleep 5
done
