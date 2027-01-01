"""Structured auto-ontology: catalog -> per-table terms -> declared+semantic FK -> term families -> metrics.
Incremental: skips certified/manual concepts. Semantic FK requires data validation."""
import json
from sqlalchemy import create_engine, select, text
from ontology_metamodel import (Source, CatalogTable, CatalogColumn, Concept, Attribute,
                                Relationship, Mapping, Metric)
from .db_catalog import introspect
from .extract import _parse_json

SYS = '你是数据建模专家。根据表结构命名业务术语并描述列。只输出JSON，不要解释。'
FK_SYS = '你是数据建模专家。判断某列是否引用另一表的主键。只输出JSON。'
METRIC_SYS = '你是数据分析专家。根据SQL命名业务指标并关联术语。只输出JSON。'


def ingest_catalog(db, source_id: str, only_tables: list | None = None) -> dict:
    src = db.get(Source, source_id)
    schema = src.config.get('schema', 'public')
    tables = introspect(src.config['url'], schema, only_tables)
    new = 0
    for t in tables:
        ct = db.scalar(select(CatalogTable).where(CatalogTable.source_id == source_id, CatalogTable.schema == t['schema'], CatalogTable.name == t['name']))
        if not ct:
            ct = CatalogTable(source_id=source_id, name=t['name'], schema=t['schema'], description=t['comment'], row_count=t['row_count'])
            db.add(ct); db.flush(); new += 1
        else:
            ct.description = t['comment'] or ct.description; ct.row_count = t['row_count']
        for c in t['columns']:
            cc = db.scalar(select(CatalogColumn).where(CatalogColumn.table_id == ct.id, CatalogColumn.name == c['name']))
            if not cc:
                db.add(CatalogColumn(table_id=ct.id, name=c['name'], dtype=c['type'], description=c['comment'], nullable=c['nullable']))
            else:
                cc.dtype = c['type']; cc.description = c['comment'] or cc.description
    db.flush()
    return {'tables': len(tables), 'new_tables': new}


def _signature(t):
    return tuple(sorted((c['name'], c['type']) for c in t['columns']))


def detect_families(tables):
    groups: dict = {}
    for t in tables:
        groups.setdefault(_signature(t), []).append(t['name'])
    return [names for names in groups.values() if len(names) > 1]


def _concept_for_table(db, source_id, table_name):
    m = db.scalar(select(Mapping).where(Mapping.subject_type == 'concept', Mapping.source_id == source_id,
                                        Mapping.locator['table'].astext == table_name))
    return db.get(Concept, m.subject_id) if m else None


def _looks_like_key(name, dtype):
    n = name.lower()
    return n.endswith(('_id', '_ref', '_key', '_no', '_code')) and 'INT' in dtype.upper()


def _validate_fk(eng, schema, st, sc, tt, tc):
    with eng.connect() as conn:
        total, distinct, nonnull = conn.execute(text(f'SELECT COUNT(*), COUNT(DISTINCT "{tc}"), COUNT("{tc}") FROM "{schema}"."{tt}"')).first()
        if total == 0 or distinct != total or nonnull != total:
            return False
        bad = conn.execute(text(f'SELECT COUNT(*) FROM "{schema}"."{st}" s WHERE s."{sc}" IS NOT NULL AND NOT EXISTS (SELECT 1 FROM "{schema}"."{tt}" t WHERE t."{tc}" = s."{sc}")')).scalar()
        return bad == 0


def infer_semantic_fks(db, gw, src, tables, table_concept, schema='public'):
    eng = create_engine(src.config['url'])
    by_name = {t['name']: t for t in tables}
    declared = {t['name']: {c for fk in t['fks'] for c in fk['columns']} for t in tables}
    pk_map = {t['name']: t['pk'][0] for t in tables if len(t['pk']) == 1}
    inferred = []; rel_count = 0
    for t in tables:
        for col in t['columns']:
            cn = col['name']
            if cn in declared.get(t['name'], set()) or cn in t['pk'] or not _looks_like_key(cn, col['type']):
                continue
            cands = [tn for tn in pk_map if tn != t['name']]
            if not cands:
                continue
            with eng.connect() as conn:
                vals = [r[0] for r in conn.execute(text(f'SELECT DISTINCT "{cn}" FROM "{schema}"."{t["name"]}" WHERE "{cn}" IS NOT NULL LIMIT 20')).all()]
            if not vals:
                continue
            cand_desc = '; '.join(f'{tn}.{pk_map[tn]} ({by_name[tn]["comment"]})' for tn in cands)
            user = (f'列 {t["name"]}.{cn} (类型 {col["type"]}, 描述 {col["comment"]}, 样本 {vals[:5]}) 可能引用哪个表主键？'
                    f'候选: {cand_desc}。输出JSON {{"target_table":"表名或null","target_column":"列名","confidence":0.0到1.0}}')
            try:
                data = _parse_json(gw.chat([{'role': 'system', 'content': FK_SYS}, {'role': 'user', 'content': user}], max_tokens=256, think=False)) or {}
            except Exception:
                data = {}
            tt = data.get('target_table'); tc = data.get('target_column') or pk_map.get(tt)
            if not tt or tt not in pk_map or not tc:
                continue
            if not _validate_fk(eng, schema, t['name'], cn, tt, tc):
                continue
            child = table_concept.get(t['name']); parent = table_concept.get(tt)
            if child and parent:
                kind = f'{t["name"]}.{cn}->{tt} (semantic)'
                if not db.scalar(select(Relationship).where(Relationship.from_concept == child, Relationship.to_concept == parent, Relationship.kind == kind)):
                    db.add(Relationship(from_concept=child, to_concept=parent, kind=kind,
                                        description=f'语义外键 {cn} 引用 {tt}.{tc}（数据验证通过）',
                                        validated=True, confidence=float(data.get('confidence', 0.8)),
                                        join_path={'from_table': t['name'], 'from_columns': [cn], 'to_table': tt, 'to_columns': [tc], 'inferred': True}))
                    rel_count += 1; inferred.append(kind)
    eng.dispose()
    return {'relationships': rel_count, 'inferred': inferred}


def compile_source(db, gw, source_id: str, only_tables: list | None = None) -> dict:
    src = db.get(Source, source_id)
    domain_id = src.domain_id
    schema = src.config.get('schema', 'public')
    tables = introspect(src.config['url'], schema, only_tables)
    ingest_catalog(db, source_id, only_tables)
    families = detect_families(tables)
    family_of = {n: fam for fam in families for n in fam}
    table_concept: dict = {}
    stats = {'concepts': 0, 'attributes': 0, 'relationships': 0, 'skipped': 0, 'families': families, 'errors': []}
    for t in tables:
        existing = _concept_for_table(db, source_id, t['name'])
        if existing and (existing.cert_state in ('reviewed', 'certified') or existing.gen_status == 'manual'):
            table_concept[t['name']] = existing.id
            stats['skipped'] += 1
            continue
        col_desc = '\n'.join(f"- {c['name']} ({c['type']}) {c['comment']}" for c in t['columns'])
        sample_str = json.dumps(t['sample'], ensure_ascii=False, default=str)[:600]
        user = (f"表名: {t['name']}\n表注释: {t['comment']}\n列:\n{col_desc}\n样本:\n{sample_str}\n"
                '输出JSON: {"term":"英文术语名","display_name":"中文","description":"一句话","columns":{"列名":"描述"}}')
        try:
            out = gw.chat([{'role': 'system', 'content': SYS}, {'role': 'user', 'content': user}], max_tokens=1024, think=False)
            data = _parse_json(out) or {}
        except Exception as e:
            data = {}; stats['errors'].append(f"{t['name']}: {str(e)[:100]}")
        term = data.get('term') or t['name']
        display = data.get('display_name') or t['comment'] or t['name']
        desc = data.get('description') or t['comment'] or ''
        c = existing or db.scalar(select(Concept).where(Concept.domain_id == domain_id, Concept.name == term))
        if not c:
            c = Concept(domain_id=domain_id, name=term, display_name=display, description=desc, gen_status='auto')
            db.add(c); db.flush()
            try:
                c.embedding = gw.embed([f'{term} {display} {desc}'])[0]
            except Exception:
                pass
            stats['concepts'] += 1
        if t['name'] in family_of:
            note = '同构族: ' + '/'.join(family_of[t['name']])
            if note not in (c.description or ''):
                c.description = ((c.description or '') + ' ' + note).strip()
        table_concept[t['name']] = c.id
        if not db.scalar(select(Mapping).where(Mapping.subject_type == 'concept', Mapping.subject_id == c.id, Mapping.source_id == source_id)):
            db.add(Mapping(subject_type='concept', subject_id=c.id, source_id=source_id, locator={'table': t['name']}))
        colmap = data.get('columns') or {}
        for col in t['columns']:
            adesc = colmap.get(col['name']) or col['comment'] or ''
            a = db.scalar(select(Attribute).where(Attribute.concept_id == c.id, Attribute.name == col['name']))
            if not a:
                db.add(Attribute(concept_id=c.id, name=col['name'], dtype=col['type'], description=adesc))
                stats['attributes'] += 1
            elif adesc and not a.description:
                a.description = adesc
    for t in tables:
        child = table_concept.get(t['name'])
        for fk in t['fks']:
            parent = table_concept.get(fk['referred_table'])
            if child and parent:
                kind = f"{t['name']}.{','.join(fk['columns'])}->{fk['referred_table']}"
                if not db.scalar(select(Relationship).where(Relationship.from_concept == child, Relationship.to_concept == parent, Relationship.kind == kind)):
                    db.add(Relationship(from_concept=child, to_concept=parent, kind=kind,
                                        description=f"外键 {fk['columns']} 引用 {fk['referred_table']}.{fk['referred_columns']}",
                                        validated=True, confidence=1.0,
                                        join_path={'from_table': t['name'], 'from_columns': fk['columns'], 'to_table': fk['referred_table'], 'to_columns': fk['referred_columns']}))
                    stats['relationships'] += 1
    sem = infer_semantic_fks(db, gw, src, tables, table_concept, schema)
    stats['relationships'] += sem['relationships']
    stats['semantic_fks'] = sem['inferred']
    db.flush()
    return stats


def metrics_from_sql(db, gw, source_id: str, queries: list) -> dict:
    src = db.get(Source, source_id)
    concepts = db.scalars(select(Concept).where(Concept.domain_id == src.domain_id)).all()
    by_name = {c.name: c for c in concepts}
    term_list = ', '.join(c.name for c in concepts)
    created = 0; out = []
    for sql in queries:
        user = f'SQL: {sql}\n可用术语: {term_list}\n输出JSON {{"name":"指标英文名","display_name":"中文","description":"口径说明","term":"关联术语名"}}'
        try:
            data = _parse_json(gw.chat([{'role': 'system', 'content': METRIC_SYS}, {'role': 'user', 'content': user}], max_tokens=256, think=False)) or {}
        except Exception:
            data = {}
        name = data.get('name') or 'metric'
        c = by_name.get(data.get('term')) or (concepts[0] if concepts else None)
        if not c:
            continue
        if not db.scalar(select(Metric).where(Metric.concept_id == c.id, Metric.name == name)):
            db.add(Metric(concept_id=c.id, name=name, description=data.get('description') or '', sql_text=sql))
            created += 1; out.append({'name': name, 'term': c.name, 'sql': sql})
    db.flush()
    return {'created': created, 'metrics': out}
