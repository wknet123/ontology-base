from fastapi import FastAPI, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import IngestJob
from .db import get_db
from .routers import upload, documents, instances, light_ontologies, feishu, database, source_actions, browse

app = FastAPI(title='Ontology Base Ingestion', version='0.1.0')
for r in (upload, documents, instances, light_ontologies, feishu, database, source_actions, browse):
    app.include_router(r.router)

CONNECTORS = [
    {'kind': 'upload', 'name': '文档上传', 'status': 'available'},
    {'kind': 'api', 'name': 'API 接入', 'status': 'planned'},
    {'kind': 'database', 'name': '业务数据库', 'status': 'available'},
    {'kind': 'feishu_drive', 'name': '飞书网盘', 'status': 'available'},
]


@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'ingestion'}


@app.get('/api/v1/connectors')
def connectors():
    return CONNECTORS


@app.get('/api/v1/jobs')
def list_jobs(db: Session = Depends(get_db)):
    rows = db.scalars(select(IngestJob).order_by(IngestJob.created_at.desc()).limit(100)).all()
    return [{'id': j.id, 'source_id': j.source_id, 'kind': j.kind, 'state': j.state, 'stats': j.stats, 'error': j.error} for j in rows]
