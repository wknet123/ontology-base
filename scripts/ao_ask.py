import sys, json, urllib.request, urllib.error
cookie = ''
for line in open('/tmp/ao_cookies'):
    if 'better-auth.session_token' in line:
        parts = line.strip().split('\t')
        cookie = 'better-auth.session_token=' + parts[-1]
q = sys.argv[1]
req = urllib.request.Request('http://localhost:3000/api/chat/completions', data=json.dumps({'question': q}).encode(), headers={'Content-Type': 'application/json', 'Origin': 'http://localhost:3000', 'Cookie': cookie})
try:
    resp = urllib.request.urlopen(req, timeout=180)
except urllib.error.HTTPError as e:
    print('HTTP', e.code, e.read().decode()[:200]); sys.exit(0)
result = None
for line in resp:
    line = line.decode().strip()
    if line.startswith('data:'):
        try:
            d = json.loads(line[5:].strip())
            if d.get('type') == 'result':
                result = d.get('answer')
        except Exception:
            pass
if result:
    print('AO sql:', result.get('sql_code'))
    print('AO db_response:', json.dumps(result.get('sql_response_from_db'), ensure_ascii=False, default=str)[:400])
    print('AO response:', (result.get('response') or '')[:200])
else:
    print('AO no result')
