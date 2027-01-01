import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    return json.load(urllib.request.urlopen(r, timeout=200))
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
wwi = [s for s in req(CORE, '/api/v1/sources') if s['name'] == 'wwi-sales'][0]['id']
qs = [
    'How many customers are there?',
    'How many orders were placed in year 2015?',
    'What is the total sales amount (quantity times unitprice) across all order lines?',
    'Top 5 customers by number of orders, show customerid and count.',
    'Top 5 stock items by total quantity ordered, show item names.',
    'How many customers have more than 100 orders?',
]
for q in qs:
    r = req(CORE, '/api/v1/query', {'question': q, 'source_id': wwi})
    print('Q:', q)
    print('  SQL:', r.get('sql'))
    print('  ROWS:', json.dumps(r.get('rows'), ensure_ascii=False, default=str)[:220])
    print('  ERR:', r.get('error'))
