#!/bin/bash
# Rebuilds, re-imports and restarts the local test n8n + mock.
set -e
cd "$(dirname "$0")/.."
# Needs Node 24+ and n8n 2.50.x. Point these at your own install if needed.
[ -n "$NODE_DIR" ] && export PATH=$NODE_DIR:$PATH
export N8N_USER_FOLDER=${N8N_USER_FOLDER:-$PWD/test/.n8n} N8N_ENCRYPTION_KEY=testkey123456
N=${N8N_BIN:-n8n}
mkdir -p "$N8N_USER_FOLDER"
pkill -f "n8n start" || true; pkill -f mock-server.js || true; sleep 3
python3 test/build_workflows.py >/dev/null && python3 test/make_test_copy.py >/dev/null
$N import:credentials --input=test/out/test-creds.json >/dev/null 2>&1 || true
$N import:workflow --input=test/out/test-lead-flow.json >/dev/null 2>&1
$N import:workflow --input=test/out/test-assistant.json >/dev/null 2>&1
$N publish:workflow --id=testLeadFlow01 >/dev/null 2>&1
$N publish:workflow --id=testAssistant01 >/dev/null 2>&1
nohup node test/mock-server.js > /tmp/mock.log 2>&1 &
N8N_LISTEN_ADDRESS=0.0.0.0 N8N_PORT=5690 N8N_RUNNERS_BROKER_PORT=5691 GENERIC_TIMEZONE=Asia/Kolkata TZ=Asia/Kolkata N8N_DIAGNOSTICS_ENABLED=false nohup $N start > /tmp/n8n.log 2>&1 &
for i in $(seq 1 60); do curl -s --noproxy '*' 127.0.0.1:5690/healthz >/dev/null 2>&1 && break; sleep 2; done
sleep 8; echo restarted
