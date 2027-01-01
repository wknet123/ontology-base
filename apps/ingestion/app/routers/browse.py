from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ontology_metamodel import Source
from ..db import get_db
from ..gateway import gw
from ..services import browse
from ..services.structured_compile import ingest_catalog, compile_source

router = APIRouter(prefix='/api/v1', tags=['browse'])


def _src(db, source_id, kind):
    s = db.get(Source, source_id)
    if not s:
        raise HTTPException(404, 'source not found')
    if s.kind != kind:
        raise HTTPException(400, f'source kind is {s.kind}, expected {kind}')
    return s


@router.get('/database/schemas')
def schemas(source_id: str, db: Session = Depends(get_db)):
    s = _src(db, source_id, 'database')
    try:
        return browse.db_schemas(s.config['url'])
    except Exception as e:
        raise HTTPException(400, f'{type(e).__name__}: {e}')


@router.get('/database/tables')
def tables(source_id: str, schema: str = 'public', db: Session = Depends(get_db)):
    s = _src(db, source_id, 'database')
    try:
        return browse.db_tables(s.config['url'], schema)
    except Exception as e:
        raise HTTPException(400, f'{type(e).__name__}: {e}')


@router.get('/database/columns')
def columns(source_id: str, table: str, schema: str = 'public', db: Session = Depends(get_db)):
    s = _src(db, source_id, 'database')
    try:
        return browse.db_columns(s.config['url'], schema, table)
    except Exception as e:
        raise HTTPException(400, f'{type(e).__name__}: {e}')


@router.get('/database/rows')
def rows(source_id: str, table: str, schema: str = 'public', limit: int = 20, db: Session = Depends(get_db)):
    s = _src(db, source_id, 'database')
    try:
        return browse.db_rows(s.config['url'], schema, table, limit)
    except Exception as e:
        raise HTTPException(400, f'{type(e).__name__}: {e}')


class SelectBody(BaseModel):
    source_id: str
    schema: str | None = None
    tables: list[str]


@router.post('/database/ingest-select')
def ingest_select(body: SelectBody, db: Session = Depends(get_db)):
    s = _src(db, body.source_id, 'database')
    if body.schema:
        cfg = dict(s.config or {}); cfg['schema'] = body.schema; s.config = cfg; db.commit()
    try:
        ingest_catalog(db, body.source_id, body.tables)
        stats = compile_source(db, gw, body.source_id, body.tables)
        db.commit()
        return {'ok': True, 'tables': body.tables, 'stats': stats}
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f'{type(e).__name__}: {e}')


@router.get('/feishu/root')
def feishu_root(source_id: str, db: Session = Depends(get_db)):
    s = _src(db, source_id, 'feishu_drive')
    try:
        cfg = s.config or {}
        c = browse.feishu_client(cfg)
        root = cfg.get('folder_token') or c.root_folder()
        return {'root_token': root, 'children': browse.feishu_children(c, root)}
    except Exception as e:
        raise HTTPException(400, f'{type(e).__name__}: {e}')


@router.get('/feishu/tree')
def feishu_tree(source_id: str, folder_token: str, db: Session = Depends(get_db)):
    s = _src(db, source_id, 'feishu_drive')
    try:
        c = browse.feishu_client(s.config or {})
        return browse.feishu_children(c, folder_token)
    except Exception as e:
        raise HTTPException(400, f'{type(e).__name__}: {e}')


@router.get('/feishu/preview')
def feishu_preview(source_id: str, token: str, type: str = 'docx', db: Session = Depends(get_db)):
    s = _src(db, source_id, 'feishu_drive')
    try:
        c = browse.feishu_client(s.config or {})
        return browse.feishu_preview(c, token, type)
    except Exception as e:
        raise HTTPException(400, f'{type(e).__name__}: {e}')
