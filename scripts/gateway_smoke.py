from model_gateway import ModelGateway
gw = ModelGateway()
print('CONFIG', gw.cfg.llm_base_url, gw.cfg.embed_base_url, gw.cfg.rerank_base_url)
print('HEALTH', gw.health())
print('CHAT_NOTHINK', repr(gw.chat([{'role': 'user', 'content': '只输出JSON {"a":1}'}], max_tokens=512, think=False)))
print('EMBED_DIM', len(gw.embed(['合同金额'])[0]))
print('RERANK', gw.rerank('合同', ['合同金额', '今天天气']))
