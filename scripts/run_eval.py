import json, urllib.request
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode(), headers=H)
    return json.load(urllib.request.urlopen(r, timeout=900))
res = req('/api/v1/eval/run', {'mode': 'all', 'k': 5})
r = res['retrieval']
print('=== RETRIEVAL recall@5 / MRR ===')
for name, v in r['summary'].items():
    print(f'  {name}: recall={v["recall@k"]} MRR={v["MRR"]}')
print('per-item (hybrid vs keyword recall):')
for it in r['items']:
    print('  ', it['query'], '| gold', it['gold'], '| hybrid', it['hybrid']['recall'], '| keyword', it['keyword']['recall'])
a = res['answer']
print('=== ANSWER with/without ontology ===')
print('  with_accuracy=', a['with_accuracy'], 'without_accuracy=', a['without_accuracy'], 'LIFT=', a['lift'])
for it in a['items']:
    print('  ', it['question'], '| with=', it['score_with'], 'without=', it['score_without'], '|', it['reason'][:60])
