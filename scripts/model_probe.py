import json, urllib.request, urllib.error

def post(url, payload, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]
    except Exception as e:
        return 'ERR', str(e)

LLM = 'http://127.0.0.1:8090'; EMB = 'http://127.0.0.1:8001'; RR = 'http://127.0.0.1:8002'
EMODEL = 'nvidia/Nemotron-3.5-Embed-1B-BF16'; RMODEL = 'nvidia/Nemotron-3.5-Rerank-8B-BF16'

s, b = post(LLM + '/v1/chat/completions', {'model': 'qwen4-35b-a3b', 'messages': [{'role': 'user', 'content': '用一句话说明什么是合同'}], 'max_tokens': 64, 'temperature': 0})
print('CHAT', s, (b['choices'][0]['message']['content'] if isinstance(b, dict) else b))

s, b = post(EMB + '/v1/embeddings', {'model': EMODEL, 'input': ['合同金额', '客户']})
print('EMBED', s, ('dim=' + str(len(b['data'][0]['embedding'])) + ' n=' + str(len(b['data']))) if isinstance(b, dict) else b)

for path, payload in [
    ('/v1/rerank', {'model': RMODEL, 'query': '合同', 'documents': ['合同金额', '今天天气']}),
    ('/rerank', {'model': RMODEL, 'query': '合同', 'documents': ['合同金额', '今天天气']}),
    ('/v1/score', {'model': RMODEL, 'text_1': '合同', 'text_2': ['合同金额', '今天天气']}),
    ('/score', {'model': RMODEL, 'text_1': '合同', 'text_2': ['合同金额', '今天天气']}),
]:
    s, b = post(RR + path, payload, timeout=30)
    print('RERANK', path, s, (json.dumps(b, ensure_ascii=False)[:220] if isinstance(b, (dict, list)) else b))
    if s == 200:
        break
