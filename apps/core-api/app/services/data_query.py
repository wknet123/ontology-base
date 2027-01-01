"""Option B grounded Text-to-SQL with rich ontology context (descriptions, sample values, joins) + retry."""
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
    url = source.config['url']
    tables = db.scalars(select(CatalogTable).where(CatalogTable.source_id == source.id)).all()
    eng = create_engine(url, connect_args={'options': '-c statement_timeout=8000'})
    tlines = []
    sample_budget = 30
    for t in tables:
        sch = t.schema or schema
        cols = db.scalars(select(CatalogColumn).where(CatalogColumn.table_id == t.id)).all()
        parts = []
        per_table = 0
        for c in cols:
            desc = f' /*{c.description}*/' if c.description else ''
            samples = ''
            dt = c.dtype.upper()
            mlen = re.search(r'\((\d+)\)', dt)
            short = 'VARCHAR' in dt and (not mlen or int(mlen.group(1)) <= 100)
            if short and sample_budget > 0 and per_table < 2:
                try:
                    with eng.connect() as conn:
                        conn.execute(text("SET statement_timeout='3000'"))
                        vals = [r[0] for r in conn.execute(text(f'SELECT DISTINCT "{c.name}" FROM (SELECT "{c.name}" FROM "{sch}"."{t.name}" LIMIT 1000) s WHERE "{c.name}" IS NOT NULL LIMIT 5')).all()]
                    if vals:
                        samples = ' e.g.[' + ', '.join(str(v)[:25] for v in vals) + ']'
                        sample_budget -= 1; per_table += 1
                except Exception:
                    pass
            parts.append(f'{c.name} {c.dtype}{desc}{samples}')
        tcomment = f' /*{t.description}*/' if t.description else ''
        tlines.append(f'{sch}.{t.name}{tcomment}: ' + '; '.join(parts))
    eng.dispose()
    concepts = db.scalars(select(Concept).where(Concept.domain_id == source.domain_id)).all()
    cids = [c.id for c in concepts]
    clines = [f'{c.name}({c.display_name}): {c.description}' for c in concepts]
    metrics = db.scalars(select(Metric).where(Metric.concept_id.in_(cids))).all() if cids else []
    mlines = [f'{m.name}: {m.sql_text}' for m in metrics if m.sql_text]
    rels = db.scalars(select(Relationship).where(Relationship.from_concept.in_(cids))).all() if cids else []
    jlines = [json.dumps(r.join_path, ensure_ascii=False) for r in rels if r.join_path]
    return '\n'.join(tlines), '\n'.join(mlines), '\n'.join(jlines[:30]), '\n'.join(clines)


def generate_sql(gw, question, ctx, error=None):
    tables_ctx, metrics_ctx, joins_ctx, concepts_ctx = ctx
    sys = '你是 Text-to-SQL 专家。根据本体上下文为问题生成 PostgreSQL 只读 SQL。只输出JSON {"sql":"SELECT...","explanation":"..."}。规则：只用提供的表/列；只读 SELECT；优先用名称列而非 ID/地理坐标列（必要时 JOIN 取名称，如州名经 cities→stateprovinces）；聚合用 SUM/COUNT/AVG；字符串用 ILIKE；参考样本值理解列含义。销售额/revenue 默认用订单明细 orderlines 的 quantity*unitprice 与订单 orders.orderdate；仅当明确问发票时才用 invoicelines/invoices。州/省名用 stateprovinces.stateprovincename，城市名用 cities 或 customers 地址列，不要用地理坐标 deliverylocation。相对时间（上周/上月/最近等）若为历史数据，参照该日期列的最大值 (SELECT MAX(col) FROM table) 而非 CURRENT_DATE。shipped/发货 用 pickingcompletedwhen（拣货完成时间）等发货标记列，而非 orderdate；不要为发货额外 join deliverymethods。补货/reorder/restock 水平：库存满足补货水平＝需补货＝quantityonhand <= reorderlevel（库存低于补货阈值），用 warehouse.stockitemholdings，join stockitems 取名称。'
    user = f'业务概念:\n{concepts_ctx}\n\n表与列(含描述/样本值):\n{tables_ctx}\n\n已审核指标口径:\n{metrics_ctx}\n\n连接关系(join_path):\n{joins_ctx}\n\n问题: {question}'
    if error:
        user += f'\n\n上次 SQL 执行报错，请修正: {error}'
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
