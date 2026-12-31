import httpx
from app.config import settings
from app.services.feishu_client import FeishuClient
BASE = 'https://open.feishu.cn/open-apis'
c = FeishuClient(settings.feishu_app_id, settings.feishu_app_secret)
h = {'Authorization': f'Bearer {c.token()}', 'Content-Type': 'application/json'}
t = 'OaXcbNxU5ocRigxONDxcu5ITnAd'
r = httpx.get(BASE + f'/docx/v1/documents/{t}', headers=h, timeout=30)
print('DOCX_INFO:', r.text[:300])
r2 = httpx.get(BASE + '/wiki/v2/spaces/get_node', params={'token': t}, headers=h, timeout=30)
print('WIKI:', r2.text[:500])
r3 = httpx.post(BASE + '/drive/v1/metas/batch_query', json={'request_docs': [{'doc_token': t, 'doc_type': 'docx'}], 'with_url': True}, headers=h, timeout=30)
print('META:', r3.text[:500])
