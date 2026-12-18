#!/bin/sh
set -eu
cd /opt/oracle-btc-529/ui
old=$(docker service inspect oraclepro --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')
test "$old" = oraclepro:night-20261217
id=$(docker ps --filter label=com.docker.swarm.service.name=oraclepro -q | head -1)
test "$(docker inspect "$id" --format '{{.Image}}')" = "$(docker image inspect "$old" --format '{{.Id}}')"
docker exec "$id" sha256sum /app/lab_monitor.py /app/static/btc-lab.js /app/templates/oracle_dashboard.html | sha256sum > previous.sha
docker exec "$id" sha256sum /app/lab_monitor.py | grep -q '^48045a3adf1bbe0f03cf8821aa4d843047c2fd7b9ac669a67594e536ac3901c6 '
docker exec "$id" sha256sum /app/static/btc-lab.js | grep -q '^2dc7a7cb226446e8e283b0476853642580d4bc8307531054a756c90899a0171d '
docker cp "$id":/app/templates/oracle_dashboard.html ./oracle_dashboard.html
grep 'btc-lab.js' oracle_dashboard.html
sed -i 's|btc-lab.js?v=[^"]*|btc-lab.js?v=529-1|' oracle_dashboard.html
grep -q 'btc-lab.js?v=529-1"' oracle_dashboard.html
printf '%s\n' "$old" > previous.image
chmod 644 oracle_dashboard.html lab_monitor.py btc-lab.js
docker build --network=none --pull=false -t oraclepro:quantlab529-1 .
docker run --pull=never --network=none --rm --memory=96m --cpus=0.4 --read-only -v /opt/oracle-quantlab-panel/feed:/run/quantlab:ro --entrypoint python3 oraclepro:quantlab529-1 -B -c '
import os,lab_monitor as monitor,flask
from types import SimpleNamespace
app=flask.Flask("check")
with app.test_request_context("/quantlab/btc"):
    os.environ["ORACLE_MT5_DEMO_OWNER_ID"]="local-check"
    assert monitor.serve(None)[1]==401
    assert monitor.serve(SimpleNamespace(id="not-owner"))[1]==403
    data,status,_=monitor.serve(SimpleNamespace(id="local-check"))
    assert status==200
    payload=data.get_json()
    assert "study" in payload and len(payload["comparison529"]["views"])==3
    print("owner access and primary study OK",payload["comparison529"]["stamp"])
'
docker service update --detach=false --no-resolve-image --image oraclepro:quantlab529-1 oraclepro
install -d /etc/systemd/system/oracle-quantlab-panel.service.d
printf '%s\n' '[Service]' 'ExecStartPost=-/usr/bin/python3 -B /opt/oracle-btc-529/ui/extend_quote.py' > /etc/systemd/system/oracle-quantlab-panel.service.d/observe529.conf
systemctl daemon-reload
