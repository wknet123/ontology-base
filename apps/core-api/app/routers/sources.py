from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import Source, Domain
from ..db import get_db
from ..auth import require_token
from ..schemas import SourceCreate, SourceRead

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
    return db.scalars(select(Source).order_by(Source.name)).all()


@router.post('', response_model=SourceRead, status_code=201)
def create_source(body: SourceCreate, db: Session = Depends(get_db)):
    if body.domain_id and not db.get(Domain, body.domain_id):
        raise HTTPException(404, 'domain not found')
    s = Source(**body.model_dump())
    db.add(s); db.commit(); db.refresh(s)
    return s
