"""Introspect a business database (schema-aware): tables, columns, keys, comments, counts, samples."""
from sqlalchemy import create_engine, inspect, text


def introspect(url: str, schema: str = 'public', only_tables: list | None = None) -> list[dict]:
    eng = create_engine(url)
    insp = inspect(eng)
    if schema == '*':
        schemas = [s for s in insp.get_schema_names() if s not in ('information_schema', 'pg_catalog') and not s.startswith('pg_')]
    else:
        schemas = [x.strip() for x in schema.split(',') if x.strip()]
    out = []
    for sch in schemas:
        names = insp.get_table_names(schema=sch)
        if only_tables:
            names = [n for n in names if n in only_tables]
        for tname in names:
            cols = insp.get_columns(tname, schema=sch)
            pk = insp.get_pk_constraint(tname, schema=sch)
            fks = insp.get_foreign_keys(tname, schema=sch)
            try:
                tcomment = insp.get_table_comment(tname, schema=sch).get('text') or ''
            except Exception:
                tcomment = ''
            q = f'"{sch}"."{tname}"'
            with eng.connect() as conn:
                row_count = conn.execute(text(f'SELECT COUNT(*) FROM {q}')).scalar()
                sample = conn.execute(text(f'SELECT * FROM {q} LIMIT 3')).mappings().all()
            out.append({
                'name': tname, 'schema': sch, 'comment': tcomment,
                'columns': [{'name': c['name'], 'type': str(c['type']), 'nullable': c.get('nullable', True), 'comment': c.get('comment') or ''} for c in cols],
                'pk': pk.get('constrained_columns', []),
                'fks': [{'columns': fk['constrained_columns'], 'referred_table': fk['referred_table'], 'referred_columns': fk['referred_columns']} for fk in fks],
                'row_count': int(row_count or 0),
                'sample': [dict(r) for r in sample],
            })
    eng.dispose()
    return out
