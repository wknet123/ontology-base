from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ontology_metamodel import Source
from ..db import get_db
from ..gateway import gw
from ..config import settings
from ..services.db_catalog import introspect
from ..services.structured_compile import ingest_catalog, compile_source
from ..services.feishu_client import FeishuClient
from ..services.feishu_sync import sync_source

router = APIRouter(prefix='/api/v1/sources', tags=['sources'])


def _feishu_client(cfg):
    return FeishuClient(cfg.get('app_id') or settings.feishu_app_id, cfg.get('app_secret') or settings.feishu_app_secret)


@router.post('/{source_id}/test')
def test_source(source_id: str, db: Session = Depends(get_db)):
    s = db.get(Source, source_id)
    if not s:
        raise HTTPException(404, 'source not found')
    cfg = s.config or {}
    try:
        if s.kind == 'database':
            if not cfg.get('url'):
                return {'ok': False, 'kind': s.kind, 'error': '缺少 config.url（数据库连接串），请编辑来源补充'}
            tables = introspect(cfg['url'], cfg.get('schema', 'public'))
            return {'ok': True, 'kind': s.kind, 'tables': len(tables)}
        if s.kind == 'feishu_drive':
            if not (cfg.get('app_id') or settings.feishu_app_id) or not (cfg.get('app_secret') or settings.feishu_app_secret):
                return {'ok': False, 'kind': s.kind, 'error': '缺少飞书凭据（config.app_id/app_secret 或 FEISHU_APP_ID/FEISHU_APP_SECRET env）'}
            c = _feishu_client(cfg)
            c.token()
            if cfg.get('folder_token'):
                return {'ok': True, 'kind': s.kind, 'files': len(c.list_folder(cfg['folder_token']))}
            return {'ok': True, 'kind': s.kind, 'token': True}
        if s.kind == 'upload':
            return {'ok': True, 'kind': s.kind, 'note': '上传来源无需连接测试'}
        return {'ok': False, 'kind': s.kind, 'note': '连接器待实现'}
    except Exception as e:
        return {'ok': False, 'kind': s.kind, 'error': f'{type(e).__name__}: {e}'[:300]}


@router.post('/{source_id}/run')
def run_source(source_id: str, db: Session = Depends(get_db)):
    s = db.get(Source, source_id)
    if not s:
        raise HTTPException(404, 'source not found')
    s.status = 'active'
    db.flush()
    try:
        if s.kind == 'database':
            if not (s.config or {}).get('url'):
                raise HTTPException(400, '缺少 config.url（数据库连接串），请编辑来源补充')
            ingest_catalog(db, source_id)
            stats = compile_source(db, gw, source_id)
            db.commit()
            return {'ok': True, 'kind': s.kind, 'stats': stats}
        if s.kind == 'feishu_drive':
            cfg = s.config or {}
            if not (cfg.get('app_id') or settings.feishu_app_id) or not (cfg.get('app_secret') or settings.feishu_app_secret):
                raise HTTPException(400, '缺少飞书凭据（config.app_id/app_secret 或 env）')
            return {'ok': True, 'kind': s.kind, 'stats': sync_source(db, gw, source_id)}
        if s.kind == 'upload':
            raise HTTPException(400, '上传来源请用 /api/v1/upload 提交文件')
        raise HTTPException(400, '连接器待实现')
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f'{type(e).__name__}: {e}'[:400])
