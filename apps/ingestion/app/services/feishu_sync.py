"""Feishu drive sync orchestration with incremental cursor (token -> modified_time)."""
import time
from sqlalchemy import select, or_
from ontology_metamodel import Source, Document
from ..config import settings
from .feishu_client import FeishuClient
from .ingest import ingest_bytes, remove_document
from .ontology_store import get_light_ontology


def sync_source(db, gw, source_id: str) -> dict:
    src = db.get(Source, source_id)
    if not src or src.kind != 'feishu_drive':
        raise ValueError('not a feishu_drive source')
    cfg = src.config or {}
    app_id = cfg.get('app_id') or settings.feishu_app_id
    app_secret = cfg.get('app_secret') or settings.feishu_app_secret
    if not app_id or not app_secret:
        raise ValueError('missing feishu app_id/app_secret (source config or FEISHU_APP_ID/FEISHU_APP_SECRET env)')
    client = FeishuClient(app_id, app_secret)
    lo = get_light_ontology(db, src.domain_id)
    if not lo:
        raise ValueError('no light ontology for domain; save one first')
    cursor = dict(src.sync_cursor or {})
    seen = dict(cursor.get('seen', {}))
    doc_tokens = cfg.get('doc_tokens')
    if doc_tokens:
        ver = str(cfg.get('sync_version', '1'))
        files = []
        for t in doc_tokens:
            if isinstance(t, str):
                files.append({'token': t, 'name': t, 'type': 'docx', 'modified_time': ver})
            else:
                files.append({'token': t['token'], 'name': t.get('name', t['token']), 'type': t.get('type', 'docx'), 'modified_time': ver})
    else:
        files = client.list_folder(cfg['folder_token'])
    stats = {'files': len(files), 'synced': 0, 'skipped': 0, 'removed': 0, 'entities': 0, 'errors': []}
    current_tokens = set()
    for f in files:
        token = f['token']; name = f['name']; typ = f['type']; mtime = str(f.get('modified_time', ''))
        if typ == 'folder':
            stats['skipped'] += 1; continue
        current_tokens.add(token)
        existing = db.scalar(select(Document).where(Document.source_id == source_id, Document.external_id == token))
        if existing and mtime and seen.get(token) == mtime:
            stats['skipped'] += 1; continue
        try:
            if typ in ('docx', 'doc'):
                content = client.docx_raw(token).encode('utf-8'); filename = name + '.md'
            elif typ == 'file':
                content = client.download_file(token); filename = name
            else:
                stats['skipped'] += 1; continue
            if existing:
                remove_document(db, existing.id)
            doc_id, st = ingest_bytes(db, gw, src, filename, content, lo, external_id=token)
            seen[token] = mtime
            stats['synced'] += 1; stats['entities'] += st.get('entities', 0)
        except Exception as e:
            stats['errors'].append(f'{name}: {str(e)[:120]}')
    if not doc_tokens:
        stale = db.scalars(select(Document).where(Document.source_id == source_id,
                         or_(Document.external_id.notin_(current_tokens), Document.external_id.is_(None)))).all()
        for d in stale:
            remove_document(db, d.id); stats['removed'] += 1
    cursor['seen'] = seen; cursor['last_sync'] = int(time.time())
    src.sync_cursor = cursor
    db.commit()
    return stats


def preview_files(db, source_id: str) -> list:
    src = db.get(Source, source_id)
    if not src or src.kind != 'feishu_drive':
        raise ValueError('not a feishu_drive source')
    cfg = src.config or {}
    app_id = cfg.get('app_id') or settings.feishu_app_id
    app_secret = cfg.get('app_secret') or settings.feishu_app_secret
    client = FeishuClient(app_id, app_secret)
    return client.list_folder(cfg['folder_token'])
