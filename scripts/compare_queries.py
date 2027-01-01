import json, urllib.request, subprocess
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def breq(path, data):
    r = urllib.request.Request('http://127.0.0.1:3101' + path, data=json.dumps(data).encode(), headers=H)
    return json.load(urllib.request.urlopen(r, timeout=120))
srcs = json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:3101/api/v1/sources', headers=H)))
wwi = [s for s in srcs if s['name'] == 'wwi-sales'][0]['id']
questions = [
    'How many orders does each customer have? List customerid and order count, top 5 by count.',
    'What is the total sales amount (quantity times unitprice) by customer city? Top 5 cities.',
    'List the top 5 stock items by total quantity ordered.',
]
for q in questions:
    print('==== Q:', q)
    b = breq('/api/v1/query', {'question': q, 'source_id': wwi})
    print('  B  sql:', b.get('sql'), '| rows:', json.dumps(b.get('rows'), default=str)[:150], '| err:', b.get('error'))
    ao = subprocess.run(['python3', 'scripts/ao_ask.py', q], capture_output=True, text=True, timeout=200)
    for line in ao.stdout.splitlines():
        if line.startswith('AO sql:') or line.startswith('AO db_response:'):
            print(' ', line[:200])
