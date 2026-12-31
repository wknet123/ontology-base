import httpx
from app.config import settings
from app.services.feishu_client import FeishuClient
c = FeishuClient(settings.feishu_app_id, settings.feishu_app_secret)
h = {'Authorization': f'Bearer {c.token()}'}
ft = 'WvHOfSo1Dlgrhidrguoc0s9nnTd'
r = httpx.get('https://open.feishu.cn/open-apis/wiki/v2/spaces/get_node', params={'token': ft}, headers=h, timeout=30)
print('WIKI_NODE:', r.text[:1200])
dt = 'Q5TudB13CozGhnxTlAXcLeejnib'
r2 = httpx.get('https://open.feishu.cn/open-apis/wiki/v2/spaces/get_node', params={'token': dt}, headers=h, timeout=30)
print('DOC_AS_WIKI_NODE:', r2.text[:1200])
