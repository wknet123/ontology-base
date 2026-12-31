import httpx
from sqlalchemy import select
from app.config import settings
from app.db import SessionLocal
from app.services.feishu_client import FeishuClient
from ontology_metamodel import Source
db = SessionLocal()
src = db.scalar(select(Source).where(Source.name == 'feishu-prod'))
ft = src.config['folder_token']
c = FeishuClient(settings.feishu_app_id, settings.feishu_app_secret)
h = {'Authorization': f'Bearer {c.token()}'}
r = httpx.get('https://open.feishu.cn/open-apis/drive/v1/files', params={'folder_token': ft, 'page_size': 50}, headers=h, timeout=30)
print('LIST_RAW:', r.text[:1500])
r2 = httpx.get(f'https://open.feishu.cn/open-apis/drive/v1/files/{ft}', params={'type': 'folder'}, headers=h, timeout=30)
print('META_RAW:', r2.text[:800])
db.close()
