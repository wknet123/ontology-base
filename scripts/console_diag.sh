#!/usr/bin/env bash
cd /data/myrepos/ontology-base
echo ===INDEX_ASSETS===; curl -s localhost:3100/ | grep -oE 'assets/[^"]+'
echo ===ASSET_STATUS===
for f in $(curl -s localhost:3100/ | grep -oE 'assets/[^"]+'); do curl -s -o /dev/null -w "$f %{http_code}\n" "localhost:3100/$f"; done
echo ===DIST===; docker compose exec -T console ls -la /usr/share/nginx/html/assets
echo ===LOG===; docker compose logs console --tail 8 2>&1
