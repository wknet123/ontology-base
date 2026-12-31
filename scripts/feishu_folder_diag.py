import httpx
from app.config import settings
from app.services.feishu_client import FeishuClient
c = FeishuClient(settings.feishu_app_id, settings.feishu_app_secret)
h = {'Authorization': f'Bearer {c.token()}'}
ft = 'WvHOfSo1Dlgrhidrguoc0s9nnTd'; dt = 'Q5TudB13CozGhnxTlAXcLeejnib'
r = httpx.get(f'https://open.feishu.cn/open-apis/drive/explorer/v2/folder/{ft}/children', headers=h, timeout=30)
print('LEGACY_CHILDREN:', r.text[:1200])
r2 = httpx.get('https://open.feishu.cn/open-apis/drive/explorer/v2/root_folder/meta', headers=h, timeout=30)
print('ROOT_META:', r2.text[:600])
r3 = httpx.get(f'https://open.feishu.cn/open-apis/docx/v1/documents/{dt}', headers=h, timeout=30)
print('DOCX_INFO:', r3.text[:600])
