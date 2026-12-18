#!/bin/sh
set -eu
cd /opt/oracle-btc-529
test ! -f started
test ! -e /opt/oracle-quantlab-panel/feed/comparison529.json
test ! -e state/study.json
install -d -o 65534 -g 65534 -m 700 state
cp /opt/oracle-btc-shadow/image image
chmod 755 lab
find lab -type d -exec chmod 755 {} +
install -m 644 oracle-btc-529.service oracle-btc-529.timer /etc/systemd/system/
systemctl daemon-reload
systemctl start oracle-btc-529.service || { journalctl -u oracle-btc-529.service -n 22 --no-pager; exit 1; }
test -f state/public.json
systemctl enable --now oracle-btc-529.timer
systemctl is-active oracle-btc-529.timer oracle-btc-shadow.timer
cat state/public.json
