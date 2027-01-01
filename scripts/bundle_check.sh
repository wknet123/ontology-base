#!/usr/bin/env bash
cd /data/myrepos/ontology-base
echo '=== count 接入 ==='; docker compose exec -T console sh -c 'grep -c 接入 /usr/share/nginx/html/assets/index-*.js'
echo '=== testSource ==='; docker compose exec -T console sh -c 'grep -o testSource /usr/share/nginx/html/assets/index-*.js | head -1'
echo '=== runSource ==='; docker compose exec -T console sh -c 'grep -o runSource /usr/share/nginx/html/assets/index-*.js | head -1'
echo '=== /test path ==='; docker compose exec -T console sh -c 'grep -o "/test" /usr/share/nginx/html/assets/index-*.js | head -1'
echo '=== onClick count ==='; docker compose exec -T console sh -c 'grep -o onClick /usr/share/nginx/html/assets/index-*.js | wc -l'
