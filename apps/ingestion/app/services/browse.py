"""Interactive browsing: database schemas/tables/columns/rows; feishu tree/preview."""
from sqlalchemy import create_engine, inspect, text
from .feishu_client import FeishuClient
from ..config import settings


def db_schemas(url):
    eng = create_engine(url); insp = inspect(eng)
    s = insp.get_schema_names(); eng.dispose(); return s


def db_tables(url, schema):
    eng = create_engine(url); insp = inspect(eng); out = []
    for t in insp.get_table_names(schema=schema):
        cols = insp.get_columns(t, schema=schema)
        try:
            comment = insp.get_table_comment(t, schema=schema).get('text') or ''
        except Exception:
            comment = ''
        with eng.connect() as c:
            rc = c.execute(text(f'SELECT COUNT(*) FROM "{schema}"."{t}"')).scalar()
        out.append({'name': t, 'comment': comment, 'row_count': int(rc or 0), 'column_count': len(cols)})
    eng.dispose(); return out


def db_columns(url, schema, table):
    eng = create_engine(url); insp = inspect(eng)
    cols = insp.get_columns(table, schema=schema)
    pk = insp.get_pk_constraint(table, schema=schema).get('constrained_columns', [])
    fkcols = {c for fk in insp.get_foreign_keys(table, schema=schema) for c in fk['constrained_columns']}
    out = [{'name': c['name'], 'type': str(c['type']), 'nullable': c.get('nullable', True), 'comment': c.get('comment') or '', 'primary': c['name'] in pk, 'foreign': c['name'] in fkcols} for c in cols]
    eng.dispose(); return out


def db_rows(url, schema, table, limit=20):
    eng = create_engine(url)
    with eng.connect() as c:
        res = c.execute(text(f'SELECT * FROM "{schema}"."{table}" LIMIT :lim'), {'lim': limit})
        cols = list(res.keys()); rows = [dict(r) for r in res.mappings().all()]
    eng.dispose(); return {'columns': cols, 'rows': rows}


def feishu_client(cfg):
    return FeishuClient(cfg.get('app_id') or settings.feishu_app_id, cfg.get('app_secret') or settings.feishu_app_secret)


def feishu_children(client, folder_token):
    return [{'token': f['token'], 'name': f['name'], 'type': f['type'], 'modified_time': f.get('modified_time')} for f in client.list_folder(folder_token)]


def feishu_preview(client, token, typ):
    if typ in ('docx', 'doc'):
        return {'content': client.docx_raw(token), 'type': 'docx'}
    if typ == 'file':
        data = client.download_file(token)
        try:
            return {'content': data.decode('utf-8')[:8000], 'type': 'file'}
        except Exception:
            return {'content': f'[二进制文件 {len(data)} bytes，暂不支持预览]', 'type': 'file'}
    return {'content': '', 'type': typ}
