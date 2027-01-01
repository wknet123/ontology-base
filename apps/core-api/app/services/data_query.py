"""Option B grounded Text-to-SQL: ontology context -> LLM SQL -> read-only execute on source DB."""
import json
import re
from sqlalchemy import create_engine, select, text
from ontology_metamodel import Source, CatalogTable, CatalogColumn, Concept, Metric, Relationship


def _parse(text):
    text = (text or '').strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r'\{.*\}', text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def build_context(db, source):
    schema = (source.config or {}).get('schema', 'public')
    tables = db.scalars(select(CatalogTable).where(CatalogTable.source_id == source.id)).all()
    tlines = []
    for t in tables:
        cols = db.scalars(select(CatalogColumn).where(CatalogColumn.table_id == t.id)).all()
        colstr = ', '.join(f'{c.name} {c.dtype}' for c in cols)
        tlines.append(f'{schema}.{t.name} ({colstr})')
    concepts = db.scalars(select(Concept).where(Concept.domain_id == source.domain_id)).all()
    cids = [c.id for c in concepts]
    metrics = db.scalars(select(Metric).where(Metric.concept_id.in_(cids))).all() if cids else []
    mlines = [f'{m.name}: {m.sql_text}' for m in metrics if m.sql_text]
    rels = db.scalars(select(Relationship).where(Relationship.from_concept.in_(cids))).all() if cids else []
    jlines = [json.dumps(r.join_path, ensure_ascii=False) for r in rels if r.join_path]
    return '\n'.join(tlines), '\n'.join(mlines), '\n'.join(jlines[:20])


def generate_sql(gw, question, tables_ctx, metrics_ctx, joins_ctx):
    sys = '你是 Text-to-SQL 专家。根据本体上下文为问题生成 PostgreSQL 只读 SQL。只输出JSON {"sql":"SELECT...","explanation":"..."}。只用提供的表/列；只读 SELECT；聚合用 SUM/COUNT/AVG；字符串用 ILIKE。'
    user = f'表与列:\n{tables_ctx}\n\n已审核指标口径:\n{metrics_ctx}\n\n连接关系:\n{joins_ctx}\n\n问题: {question}'
    out = gw.chat([{'role': 'system', 'content': sys}, {'role': 'user', 'content': user}], max_tokens=1024, think=False)
    data = _parse(out) or {}
    return data.get('sql', ''), data.get('explanation', '')


def execute_sql(url, sql, limit=100):
    s = sql.strip().rstrip(';')
    if not re.match(r'(?i)^select\b', s):
        raise ValueError('only SELECT allowed')
    if re.search(r'(?i)\b(insert|update|delete|drop|alter|truncate|grant|revoke)\b', s):
        raise ValueError('read-only violation')
    eng = create_engine(url, connect_args={'options': '-c statement_timeout=15000'})
    with eng.connect() as c:
        res = c.execute(text(s))
        cols = list(res.keys())
        rows = [dict(r) for r in res.mappings().fetchmany(limit)]
    eng.dispose()
    return cols, rows
