import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token'}
def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=60))
docs = get('http://127.0.0.1:3102/api/v1/documents')
d = [x for x in docs if '培训' in x['title']][0]
det = get('http://127.0.0.1:3102/api/v1/documents/' + d['id'])
print('DOC:', d['title'], '| chunks:', len(det['chunks']))
for c in det['chunks']:
    print('=== chunk', c['seq'], '| heading:', c['heading_path'], '===')
    print(c['text'])
