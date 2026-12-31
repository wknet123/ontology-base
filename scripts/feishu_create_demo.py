import httpx
from app.config import settings
from app.services.feishu_client import FeishuClient
BASE = 'https://open.feishu.cn/open-apis'
FT = 'WvHOfSo1Dlgrhidrguoc0s9nnTd'
c = FeishuClient(settings.feishu_app_id, settings.feishu_app_secret)
h = {'Authorization': f'Bearer {c.token()}', 'Content-Type': 'application/json'}
r = httpx.post(BASE + '/docx/v1/documents', json={'folder_token': FT, 'title': '采购合同演示'}, headers=h, timeout=30)
d = r.json()
print('CREATE:', r.text[:400])
if d.get('code') != 0:
    raise SystemExit(0)
doc_id = d['data']['document']['document_id']
lines = ['采购合同', '合同编号：FEISHU-2026-001', '甲方：北京星辰科技有限公司', '乙方：上海云端数据服务有限公司',
         '本合同金额为人民币 800,000 元，签署日期 2026-06-01，合同状态为 active。', '本合同替代旧合同 FEISHU-2025-088。']
blocks = [{'block_type': 2, 'text': {'elements': [{'text_run': {'content': ln}}], 'style': {}}} for ln in lines]
r2 = httpx.post(BASE + f'/docx/v1/documents/{doc_id}/blocks/{doc_id}/children', json={'children': blocks, 'index': 0}, headers=h, timeout=30)
print('INSERT:', r2.text[:300])
print('DOC_TOKEN:', doc_id)
