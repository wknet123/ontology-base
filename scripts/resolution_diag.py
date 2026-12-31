from sqlalchemy import select
from app.db import SessionLocal
from app.gateway import gw
from app.services.resolution import embed_missing, cosine_distance
from ontology_metamodel import Instance, Concept, Domain
db = SessionLocal()
dom = db.scalar(select(Domain).where(Domain.name == 'xinlv'))
cc = db.scalar(select(Concept).where(Concept.domain_id == dom.id, Concept.name == 'Contact'))
insts = db.scalars(select(Instance).where(Instance.concept_id == cc.id)).all()
embed_missing(db, gw, insts)
db.commit()
print('CONTACTS:')
for i in insts:
    print('  ', i.natural_key, i.attrs)
print('PAIRWISE COSINE DISTANCES:')
for a in range(len(insts)):
    for b in range(a + 1, len(insts)):
        d = cosine_distance(insts[a].embedding, insts[b].embedding)
        print(f'  {d:.3f}  {insts[a].natural_key} <-> {insts[b].natural_key}')
db.close()
