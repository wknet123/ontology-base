#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
TOKEN=ontology-dev-token
BASE=http://127.0.0.1:3102
DID=$(curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:3101/api/v1/domains | python3 -c 'import sys,json;print([d["id"] for d in json.load(sys.stdin) if d["name"]=="finance"][0])')
echo "domain=$DID"
RESP=$(curl -s -H "Authorization: Bearer $TOKEN" -F "file=@scripts/sample_contract.md" -F "domain_id=$DID" -F "light_ontology=<domains/finance.yaml" -F "source_name=demo-upload" "$BASE/api/v1/upload")
echo "UPLOAD: $RESP"
echo '=== instances ==='
curl -s -H "Authorization: Bearer $TOKEN" "$BASE/api/v1/instances?domain_id=$DID" | python3 -m json.tool
IID=$(curl -s -H "Authorization: Bearer $TOKEN" "$BASE/api/v1/instances?domain_id=$DID" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d[0]["id"] if d else "")')
if [ -n "$IID" ]; then echo '=== instance detail ==='; curl -s -H "Authorization: Bearer $TOKEN" "$BASE/api/v1/instances/$IID" | python3 -m json.tool; fi
