import os
from sqlalchemy import create_engine, inspect
pw = os.environ['WWI_PW']
eng = create_engine(f'postgresql+psycopg://postgres:{pw}@host.docker.internal:5432/wideworldimporters')
insp = inspect(eng)
print('SCHEMAS:', insp.get_schema_names())
for sch in ['sales', 'warehouse', 'purchasing']:
    tabs = insp.get_table_names(schema=sch)
    print(f'--- {sch}: {len(tabs)} tables ---')
    for t in tabs:
        cols = insp.get_columns(t, schema=sch)
        fks = insp.get_foreign_keys(t, schema=sch)
        print(f'   {t}: cols={len(cols)} fks={len(fks)}')
eng.dispose()
