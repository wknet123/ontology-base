"""Mock Feishu sync: exercises orchestration + incremental skip without real credentials."""
from sqlalchemy import select
from app.db import SessionLocal
from app.gateway import gw
from app.services import feishu_sync
from app.services.ontology_store import get_light_ontology
from ontology_metamodel import Source, Domain, Instance


class FakeClient:
    def __init__(self, *a, **k):
        pass
    def list_folder(self, folder):
        return [{'token': 'doc1', 'name': '飞书测试合同', 'type': 'docx', 'modified_time': '100'},
                {'token': 'sub', 'name': '子文件夹', 'type': 'folder', 'modified_time': '1'}]
    def docx_raw(self, token):
        return '# 飞书测试合同\n合同编号：FC-001\n甲方：测试科技有限公司\n本合同金额 500000 元，签署日期 2026-01-01，状态 active。'


feishu_sync.FeishuClient = FakeClient
db = SessionLocal()
fin = db.scalar(select(Domain).where(Domain.name == 'finance'))
src = db.scalar(select(Source).where(Source.name == 'mock-feishu'))
if not src:
    src = Source(kind='feishu_drive', domain_id=fin.id, name='mock-feishu',
                 config={'app_id': 'x', 'app_secret': 'y', 'folder_token': 'z'})
    db.add(src); db.commit()
print('light ontology present:', get_light_ontology(db, fin.id) is not None)
print('SYNC1:', feishu_sync.sync_source(db, gw, src.id))
print('SYNC2 (incremental skip):', feishu_sync.sync_source(db, gw, src.id))
inst = db.scalars(select(Instance).where(Instance.natural_key == 'FC-001')).all()
print('FC-001:', [(i.natural_key, i.attrs) for i in inst])
db.close()
