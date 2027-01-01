from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import Source, Domain, cleanup_source
from ..db import get_db
from ..auth import require_token
from ..schemas import SourceCreate, SourceRead
from ..services.references import source_refs
from ..services.disconnect import disconnect_source

router = APIRouter(prefix='/api/v1/sources', tags=['sources'], dependencies=[Depends(require_token)])

CONNECTOR_KINDS = [
    {'kind': 'upload', 'name': '文档上传', 'status': 'planned', 'description': 'PDF/DOCX/MD/TXT/HTML 解析与分块'},
    {'kind': 'api', 'name': 'API 接入', 'status': 'planned', 'description': 'REST 拉取 / Webhook 推送'},
    {'kind': 'database', 'name': '业务数据库', 'status': 'available', 'description': 'PostgreSQL/MySQL catalog 摄入 + 自动本体编译'},
    {'kind': 'feishu_drive', 'name': '飞书网盘', 'status': 'available', 'description': '云文档/文件夹增量同步（docx 导出/文件下载）'},
]


@router.get('/kinds')
def list_kinds():
    return CONNECTOR_KINDS


@router.get('', response_model=list[SourceRead])
def list_sources(db: Session = Depends(get_db)):
    from sqlalchemy import func
    from ontology_metamodel import Document, CatalogTable
    rows = db.scalars(select(Source).order_by(Source.name)).all()
    doc_counts = {sid: n for sid, n in db.execute(select(Document.source_id, func.count()).group_by(Document.source_id)).all()}
    cat_counts = {sid: n for sid, n in db.execute(select(CatalogTable.source_id, func.count()).group_by(CatalogTable.source_id)).all()}
    out = []
    for s in rows:
        d = doc_counts.get(s.id, 0); c = cat_counts.get(s.id, 0)
        out.append({**SourceRead.model_validate(s).model_dump(), 'ingested': (d + c) > 0, 'documents': d, 'catalog_tables': c})
    return out


@router.post('', response_model=SourceRead, status_code=201)
def create_source(body: SourceCreate, db: Session = Depends(get_db)):
    if body.domain_id and not db.get(Domain, body.domain_id):
        raise HTTPException(404, 'domain not found')
    s = Source(**body.model_dump())
    db.add(s); db.commit(); db.refresh(s)
    return s


class SourceUpdate(BaseModel):
    name: str | None = None
    domain_id: str | None = None
    config: dict | None = None
    status: str | None = None


@router.patch('/{source_id}', response_model=SourceRead)
def update_source(source_id: str, body: SourceUpdate, db: Session = Depends(get_db)):
    s = db.get(Source, source_id)
    if not s:
        raise HTTPException(404, 'source not found')
    if body.domain_id is not None:
        if body.domain_id and not db.get(Domain, body.domain_id):
            raise HTTPException(404, 'domain not found')
        s.domain_id = body.domain_id or None
    if body.name is not None:
        s.name = body.name
    if body.status is not None:
        s.status = body.status
    if body.config is not None:
        merged = dict(s.config or {}); merged.update(body.config); s.config = merged
    db.commit(); db.refresh(s)
    return s


@router.get('/{source_id}/references')
def source_references(source_id: str, db: Session = Depends(get_db)):
    if not db.get(Source, source_id):
        raise HTTPException(404, 'source not found')
    return source_refs(db, source_id)


@router.post('/{source_id}/disconnect')
def disconnect(source_id: str, db: Session = Depends(get_db)):
    r = disconnect_source(db, source_id)
    if r is None:
        raise HTTPException(404, 'source not found')
    return r


@router.delete('/{source_id}')
def delete_source(source_id: str, force: bool = False, db: Session = Depends(get_db)):
    s = db.get(Source, source_id)
    if not s:
        raise HTTPException(404, 'source not found')
    refs = source_refs(db, source_id)
    if refs['total'] > 0 and not force:
        raise HTTPException(409, detail={'message': '来源被本体引用，需 force=true 强制删除', 'references': refs})
    cleanup = cleanup_source(db, source_id)
    db.delete(s); db.commit()
    return {'deleted': source_id, 'forced': force, 'references': refs, 'ontology_cleanup': cleanup}
